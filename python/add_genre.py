import base64
import getpass
import json
import os
import sys
import time
from collections import Counter

import pandas as pd
import requests

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "spotify_streaming_clean.csv")
OUT = os.path.join(HERE, "spotify_streaming_clean_with_genre.csv")
CACHE = os.path.join(HERE, "artist_genre_cache.json")

BROAD_RULES = [
    ("Metal", ["metal", "metalcore", "deathcore", "djent"]),
    ("Hip-Hop/Rap", ["hip hop", "hip-hop", "hiphop", "rap", "trap", "drill",
                     "grime", "boom bap", "phonk", "plugg"]),
    ("Lo-Fi/Chill", ["lofi", "lo-fi", "lo fi", "chillhop", "jazzhop",
                     "chill", "study", "=beats", "sleep", "relax", "meditation",
                     "ambient", "downtempo", "kalimba", "soothing",
                     "easy listening"]),
    ("R&B/Soul", ["r&b", "rnb", "soul", "funk", "neo soul", "motown"]),
    ("Latin", ["latin", "reggaeton", "bachata", "salsa", "cumbia", "corrido",
               "banda", "dembow", "urbano", "musica mexicana", "sertanejo",
               "funk carioca", "mpb"]),
    ("Afrobeats/Reggae", ["afro", "amapiano", "reggae", "dancehall", "soca",
                          "highlife"]),
    ("Country", ["country", "bluegrass", "americana"]),
    ("Jazz/Blues", ["jazz", "blues", "swing", "bossa nova"]),
    ("Classical", ["classical", "orchestra", "baroque", "opera", "chamber",
                   "neoclassical", "piano"]),
    ("Soundtrack", ["soundtrack", "score", "video game", "anime", "musical",
                    "broadway", "show tunes", "=ost", "=game"]),
    ("Electronic/Dance", ["edm", "house", "techno", "trance", "dubstep",
                          "electro", "electronic", "dance", "drum and bass",
                          "dnb", "garage", "bass", "hardstyle", "idm",
                          "synthwave", "future", "nightcore"]),
    ("Alternative/Indie", ["indie", "alternative", "alt ", "emo", "punk",
                           "shoegaze", "bedroom", "post-", "grunge"]),
    ("Rock", ["rock"]),
    ("Folk/Acoustic", ["folk", "singer-songwriter", "acoustic"]),
    ("Pop", ["pop", "k-pop", "kpop", "j-pop", "boy band", "girl group",
             "vocaloid", "utaite"]),
]

ALLOWED = [b for b, _ in BROAD_RULES] + ["Other/Unknown"]
OVERRIDES = os.path.join(HERE, "genre_overrides.csv")


def to_broad(detailed):
    votes = Counter()
    for rank, g in enumerate(detailed):
        g = g.lower()
        for broad, keys in BROAD_RULES:
            if any((g == k[1:]) if k.startswith("=") else (k in g)
                   for k in keys):
                votes[broad] += 1.0 / (1 + rank * 0.25)
                break
    if not votes:
        return "Other/Unknown"
    return votes.most_common(1)[0][0]


class Spotify:
    def __init__(self, cid, secret):
        self.cid, self.secret = cid, secret
        self.token, self.expires = None, 0
        self.disabled = os.environ.get("SKIP_SPOTIFY") == "1"

    def _auth(self):
        b = base64.b64encode(f"{self.cid}:{self.secret}".encode()).decode()
        r = requests.post("https://accounts.spotify.com/api/token",
                          data={"grant_type": "client_credentials"},
                          headers={"Authorization": f"Basic {b}"}, timeout=30)
        if r.status_code != 200:
            raise RuntimeError(f"{r.status_code} {r.text}")
        j = r.json()
        self.token = j["access_token"]
        self.expires = time.time() + j.get("expires_in", 3600) - 60

    def get(self, path):
        for attempt in range(6):
            if not self.token or time.time() > self.expires:
                self._auth()
            r = requests.get(f"https://api.spotify.com/v1/{path}",
                             headers={"Authorization": f"Bearer {self.token}"},
                             timeout=30)
            if r.status_code == 200:
                return r.json()
            if r.status_code == 429:
                wait = int(r.headers.get("Retry-After", "5")) + 1
                if wait > 120:
                    print(f"  Spotify daily limit reached (wait {wait // 3600}h). "
                          "Switching to Last.fm for the remaining artists.")
                    self.disabled = True
                    return None
                print(f"  Spotify rate limit, waiting {wait}s...")
                time.sleep(wait)
                continue
            if r.status_code == 401:
                self.token = None
                continue
            if r.status_code in (500, 502, 503, 504):
                time.sleep(2 ** attempt)
                continue
            return None
        return None

    def artist_genres(self, track_uri, artist_name):
        if self.disabled:
            return []
        tid = track_uri.split(":")[-1]
        t = self.get(f"tracks/{tid}")
        time.sleep(0.15)
        if not t or not t.get("artists"):
            return []
        aid = t["artists"][0]["id"]
        for a in t["artists"]:
            if a["name"].lower() == str(artist_name).lower():
                aid = a["id"]
                break
        a = self.get(f"artists/{aid}")
        time.sleep(0.15)
        return (a or {}).get("genres", []) or []


def lastfm_tags(artist, key):
    for attempt in range(4):
        try:
            r = requests.get("https://ws.audioscrobbler.com/2.0/", params={
                "method": "artist.gettoptags", "artist": artist,
                "api_key": key, "format": "json", "autocorrect": 1},
                timeout=30)
            time.sleep(0.25)
            if r.status_code == 200:
                tags = r.json().get("toptags", {}).get("tag", [])
                return [t["name"] for t in tags[:10]]
            if r.status_code in (429, 500, 502, 503):
                time.sleep(2 ** attempt)
                continue
            return []
        except requests.RequestException:
            time.sleep(2 ** attempt)
    return []


def main():
    print("Reading", SRC)
    df = pd.read_csv(SRC, low_memory=False)

    music = df[(df["content_type"] == "Music") & df["artist"].notna()
               & df["track_uri"].notna()]
    rep = (music.groupby(["artist", "track_uri"]).size()
           .reset_index(name="n").sort_values("n", ascending=False)
           .drop_duplicates("artist").set_index("artist")["track_uri"])
    print(f"{len(rep):,} unique artists to look up")

    cache = {}
    if os.path.exists(CACHE):
        with open(CACHE, encoding="utf-8") as f:
            cache = json.load(f)
        print(f"{len(cache):,} already cached")

    todo = [a for a in rep.index if a not in cache]
    if todo:
        cid = os.environ.get("SPOTIFY_CLIENT_ID") or input("Spotify Client ID: ").strip()
        sec = os.environ.get("SPOTIFY_CLIENT_SECRET") or getpass.getpass("Spotify Client Secret (hidden): ").strip()
        lfm = os.environ.get("LASTFM_API_KEY") or getpass.getpass("Last.fm API key (hidden): ").strip()
        sp = Spotify(cid, sec)
        if sp.disabled:
            print("SKIP_SPOTIFY=1 set: using Last.fm only.")
        else:
            try:
                sp._auth()
            except Exception as e:
                sys.exit(f"Spotify login failed: {e}")

        for i, artist in enumerate(todo, 1):
            genres = sp.artist_genres(rep[artist], artist)
            source = "spotify"
            if not genres:
                genres = lastfm_tags(artist, lfm)
                source = "lastfm" if genres else "none"
            cache[artist] = {"source": source, "detailed": genres,
                             "genre": to_broad(genres)}
            if i % 50 == 0 or i == len(todo):
                with open(CACHE, "w", encoding="utf-8") as f:
                    json.dump(cache, f, ensure_ascii=False)
                print(f"  {i:,}/{len(todo):,} done")

    genre_map = {a: to_broad(v["detailed"]) for a, v in cache.items()}

    if os.path.exists(OVERRIDES):
        ov = pd.read_csv(OVERRIDES, encoding="utf-8-sig", dtype=str).fillna("")
        ov["genre"] = ov["genre"].str.strip()
        ov = ov[ov["genre"] != ""]
        bad = ov[~ov["genre"].str.strip().isin(ALLOWED)]
        if len(bad):
            print("\nThese overrides use a genre name that isn't allowed (fix spelling):")
            print(bad[["artist", "genre"]].to_string(index=False))
            print("Allowed:", ", ".join(ALLOWED))
        good = ov[ov["genre"].str.strip().isin(ALLOWED)]
        genre_map.update(dict(zip(good["artist"], good["genre"].str.strip())))
        print(f"Applied {len(good)} manual genre labels")

    df["genre"] = df["artist"].map(genre_map)
    non_music = df["content_type"] != "Music"
    df.loc[non_music, "genre"] = df.loc[non_music, "content_type"]
    df["genre"] = df["genre"].fillna("Other/Unknown")

    df.to_csv(OUT, index=False, encoding="utf-8-sig")
    print("\nSaved", OUT)

    src = Counter(v["source"] for v in cache.values())
    print("Genre source by artist:", dict(src))
    mins = (df[df["content_type"] == "Music"].groupby("genre")["minutes_played"]
            .sum().sort_values(ascending=False))
    print("\nMinutes played by genre:")
    print((mins / mins.sum() * 100).round(1).astype(str).add("%").to_string())


if __name__ == "__main__":
    main()
