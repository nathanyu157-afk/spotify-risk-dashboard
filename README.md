# Spotify Listening Analysis (Power BI)

A personal Power BI project that analyses my Spotify listening history (August 2018 to November 2026) using risk management methods.

**Full results:** [Key findings report (PDF)](Spotify-Key-Findings.pdf)

## Concentration risk

![Top artist shares and HHI by year](concentration.png)

Concentration peaked in 2024, when the top 10 artists held 49.9% of listening. HHI stayed below the 1,500 threshold in every year.

## Drawdown

![Rolling 30-day listening, running peak and drawdown](drawdown.png)

The largest fall in rolling 30-day listening was -90.5%, and the earlier peak has not been recovered.

## Peak demand by weekday and hour

![Heatmap of listening hours by weekday and hour](dashboard.png)

Total listening hours across the full history. Listening peaks overnight, and the busiest slot is Monday at 2 AM (167 hours).

## Risk angles

| Area | Question | Finding |
|---|---|---|
| Concentration risk | Am I reliant on a few artists? | HHI peaked at 544 (2024), below the 1,500 moderate threshold |
| Market risk | How volatile is daily listening? | Coefficient of variation rose from 38.4% (2021) to 94.5% (2025) |
| Drawdown | What was the largest fall? | -90.5% in rolling 30-day listening, not yet recovered |
| Operational risk | Does any device breach the error limit? | iOS (0.82%) exceeds the 0.65% limit; overall rate is 0.52% |
| Churn | Do top artists stay on top? | 27% average year-over-year retention of the top 20 |

## Data and method

- Source: Spotify Extended Streaming History (468,998 plays, 20,536 hours)
- Pipeline:
  1. [combine_history.py](python/combine_history.py) merges the JSON files, removes duplicates and converts times to Toronto time
  2. [add_genre.py](python/add_genre.py) adds genres from the Spotify and Last.fm APIs
  3. Power BI: Power Query cleaning, a Date table and DAX measures
- Genres matched at artist level; about 10% of listening is unmatched

## Limitations

- Plays can overlap across devices, so extreme values are probably overstated
- 2026 is a partial year, and data before 2021 is sparse

## Opening the project

Open `Spotify Power BI.pbip` in Power BI Desktop. The listening data is not included for privacy reasons, so visuals will be empty until it is connected to your own cleaned CSV.
