# Spotify Listening Risk Analysis

**What happens if you treat eight years of music streaming like a risk portfolio?**

I analysed 468,998 of my own Spotify plays (August 2018 to November 2026) with the same measures used to monitor market, concentration, operational and churn risk.

![Python](https://img.shields.io/badge/Python-pandas-3776AB) ![Power BI](https://img.shields.io/badge/Power%20BI-DAX%20%7C%20Power%20Query-F2C811) ![Data](https://img.shields.io/badge/Plays-468%2C998-1DB954)

**[Read the full report (PDF)](Spotify-Key-Findings.pdf)**

## Headline results

| Risk lens | Measure | Result | What it means |
|---|---|---|---|
| Concentration | Herfindahl-Hirschman Index | Peak of **544** (2024) | Diversified in every year (threshold: 1,500) |
| Market | Coefficient of variation | **38.4% → 94.5%** (2021 to 2025) | Daily listening became far less stable |
| Drawdown | Maximum peak-to-trough fall | **-90.5%** | Not recovered since January 2022 |
| Tail | 5th percentile day | **51 minutes** (median: 533) | The listening equivalent of Value at Risk |
| Operational | Error rate against a 0.65% limit | iOS at **0.82%** | The one device group in breach overall |
| Churn | Top 20 artist retention | **27%** on average | Most favourite artists change each year |

## Concentration and drawdown

| Concentration: top artist shares and HHI | Drawdown: rolling 30-day listening |
|:---:|:---:|
| <img src="concentration.png" alt="Top artist shares and HHI by year" width="420"> | <img src="drawdown.png" alt="Rolling 30-day listening, running peak and drawdown" width="340"> |
| The top 10 artists peaked at 49.9% of listening in 2024, then fell to 18.1% in 2025. | The fall took about 3.4 years from peak to trough. |

## Peak demand by weekday and hour

<img src="dashboard.png" alt="Heatmap of listening hours by weekday and hour" width="100%">

Listening peaks overnight. The busiest slot is Monday at 2 AM, with 167 hours across the full history.

## How it works

```mermaid
flowchart LR
    A[36 Spotify JSON files] --> B[Python: combine and de-duplicate]
    B --> C[Python: add genres from APIs]
    C --> D[Power Query: clean]
    D --> E[Data model and DAX]
    E --> F[Power BI dashboard]
```

| Step | File | What it does |
|---|---|---|
| 1 | [combine_history.py](python/combine_history.py) | Merges the files, removes duplicates and converts times to Toronto time |
| 2 | [add_genre.py](python/add_genre.py) | Matches artists to genres using the Spotify and Last.fm APIs |
| 3 | [Semantic model](Spotify%20Power%20BI.SemanticModel/definition) | Power Query steps, Date table and DAX measures |
| 4 | [Report](Spotify%20Power%20BI.Report) | Dashboard pages and visuals |

## Limitations

- I often play music while I sleep. This is why the median day is 533 minutes and listening peaks overnight, so the totals measure playback time, not active listening
- Overlapping plays from different devices have not been removed, so some days exceed 24 hours (the highest example is 1,830 minutes). Total hours, tail values and the drawdown are overstated by an amount I have not yet measured
- The 0.65% error limit is an illustrative threshold that I set, not an industry standard. It can be adjusted in the report
- 2026 is a partial year, and data before 2021 is sparse
- Genres are matched by artist, and about 10% of listening is unmatched

## Running the scripts

Run these from the repository root, replacing the path with the folder that holds your Spotify JSON files.

```bash
pip install -r requirements.txt
python python/combine_history.py "path/to/json_folder" python/spotify_streaming_clean.csv
python python/add_genre.py
```

The second script asks for Spotify and Last.fm API keys and saves `python/spotify_streaming_clean_with_genre.csv`.

## Opening the project

Open `Spotify Power BI.pbip` in Power BI Desktop. My listening data is not included for privacy reasons, so the visuals stay empty until the model is connected to your own cleaned CSV.
