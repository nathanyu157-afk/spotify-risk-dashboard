# Spotify Listening Analysis (Power BI)

A personal Power BI project that analyses my Spotify listening history (August 2018 to November 2026) using risk management methods.

**Full results:** [Key findings report (PDF)](Spotify-Key-Findings.pdf)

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
- Power BI: Power Query cleaning, a Date table and DAX measures
- Genres matched at artist level; about 10% of listening is unmatched

## Limitations

- Plays can overlap across devices, so extreme values are probably overstated
- 2026 is a partial year, and data before 2021 is sparse

## Opening the project

Open `Spotify Power BI.pbip` in Power BI Desktop. The listening data is not included for privacy reasons, so visuals will be empty until it is connected to your own cleaned CSV.
