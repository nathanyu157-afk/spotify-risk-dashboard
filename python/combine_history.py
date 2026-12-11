import json, glob, os, sys
import pandas as pd

src = sys.argv[1]
out = sys.argv[2]

files = sorted(glob.glob(os.path.join(src, "Streaming_History_Audio_*.json")))
rows = []
for f in files:
    with open(f, encoding="utf-8") as fh:
        rows.extend(json.load(fh))
df = pd.DataFrame(rows)
raw_n = len(df)

df = df.drop_duplicates(subset=["ts", "ms_played", "spotify_track_uri", "spotify_episode_uri", "audiobook_chapter_uri"])
dup_n = raw_n - len(df)

utc = pd.to_datetime(df["ts"], utc=True)
local = utc.dt.tz_convert("America/Toronto")

def device(p):
    p = str(p).lower()
    if "windows" in p: return "Windows PC"
    if "android" in p: return "Android"
    if "ios" in p or "iphone" in p or "ipad" in p: return "iOS"
    if "osx" in p or "mac" in p: return "Mac"
    if "web" in p: return "Web Player"
    if "cast" in p or "speaker" in p or "sonos" in p or "tv" in p or "partner" in p: return "Speaker / TV / Cast"
    return "Other"

content = pd.Series("Unknown", index=df.index)
content[df["spotify_track_uri"].notna()] = "Music"
content[df["spotify_episode_uri"].notna()] = "Podcast"
content[df["audiobook_chapter_uri"].notna()] = "Audiobook"

clean = pd.DataFrame({
    "played_at_local": local.dt.tz_localize(None),
    "played_at_utc": utc.dt.tz_localize(None),
    "date": local.dt.date,
    "year": local.dt.year,
    "month_num": local.dt.month,
    "month": local.dt.strftime("%b"),
    "weekday": local.dt.strftime("%A"),
    "weekday_num": local.dt.dayofweek + 1,
    "hour": local.dt.hour,
    "content_type": content,
    "track": df["master_metadata_track_name"],
    "artist": df["master_metadata_album_artist_name"],
    "album": df["master_metadata_album_album_name"],
    "podcast_episode": df["episode_name"],
    "podcast_show": df["episode_show_name"],
    "audiobook": df.get("audiobook_title"),
    "track_uri": df["spotify_track_uri"].fillna(df["spotify_episode_uri"]),
    "device": df["platform"].map(device),
    "platform_raw": df["platform"],
    "country": df["conn_country"],
    "ms_played": df["ms_played"].astype("int64"),
    "minutes_played": (df["ms_played"] / 60000).round(3),
    "counted_stream": df["ms_played"] >= 30000,
    "reason_start": df["reason_start"],
    "reason_end": df["reason_end"],
    "shuffle": df["shuffle"].fillna(False).astype(bool),
    "skipped": df["skipped"].fillna(False).astype(bool),
    "offline": df["offline"].fillna(False).astype(bool),
    "incognito": df["incognito_mode"].fillna(False).astype(bool),
})
clean = clean.sort_values("played_at_local").reset_index(drop=True)
clean.insert(0, "play_id", range(1, len(clean) + 1))
clean.to_csv(out, index=False, encoding="utf-8-sig", date_format="%Y-%m-%d %H:%M:%S")

print("files", len(files), "raw", raw_n, "dupes_removed", dup_n, "final", len(clean))
print("range", clean.played_at_local.min(), "->", clean.played_at_local.max())
print(clean.content_type.value_counts().to_dict())
print(clean.device.value_counts().to_dict())
print("hours total", round(clean.minutes_played.sum() / 60))
print(clean.groupby("year").minutes_played.sum().div(60).round().to_dict())
print(clean[clean.content_type=="Music"].groupby("artist").minutes_played.sum().div(60).round(1).nlargest(5).to_dict())
print("size MB", round(os.path.getsize(out) / 1e6, 1))
