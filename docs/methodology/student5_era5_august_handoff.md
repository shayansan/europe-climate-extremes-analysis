# Student 3 → Student 5: ERA5 pilot handoff

The real pilot is **August 1–31, 2020**, Copernicus ERA5 derived **daily maximum** 2 m temperature in Celsius, UTC. Study area is geographic Europe `candidate_v2` (**provisional**). Source: https://github.com/shayansan/europe-climate-extremes-analysis/pull/35

## What Student 3 provides

- `cleaned_daily_tmax.csv`: date, area label, selected valid cells, weighted mean of **grid-cell Tmax**, daily grid-cell maximum and 7-day rolling mean.
- `descriptive_statistics_tmax.csv`: across-day mean, median, sample standard deviation (ddof=1), min/max and quantiles.
- `monthly_summary_tmax.csv`: August coverage and descriptive statistics, with time and spatial-completeness flags.
- `annual_summary_tmax.csv`: August-only row; the complete-year estimate stays blank.
- `quality_report.json`: missing rows, duplicates, coverage, filters, and scientific warnings.
- `cleaned_gridcell_tmax.csv` / `daily_gridcell_distribution_tmax.csv`: produced after the 710,024-row compressed grid export passes the independent comparison with the PR #35 daily summary.

## Real 31-day reference numbers (PR #35)

- 31 days; 22,904 selected grid cells reported per day.
- Monthly mean of weighted daily regional Tmax: **22.768774 °C**.
- Highest individual grid-cell Tmax anywhere in month: **42.454 °C**, August 1.
- Highest regional weighted daily Tmax: **26.577 °C**, August 7.
- The year 2020 is **not complete** in this pilot.

## Scientific cautions

`weighted_mean_tmax_c` is the weighted regional mean of **each grid cell's daily Tmax**, not Tmean. Percentiles of 31 daily regional means are NOT grid-cell temperature percentiles. The preliminary July processing and August candidate_v2 have different geographic masks, so don't construct a time trend by joining them. Do not treat 40°C observations as heatwave events without a historical, local, multi-day threshold definition.

Statistical trend testing, Mann–Kendall, regression, GEV, Bayesian extremes, return periods and future scenarios require multiple comparable years, the approved fixed study-area mask, a documented 1991–2020 baseline (if adopted), and a missing-data/leap-day protocol.

For grid-level verification, run the analysis script using `--format grid --expected-cells 22904 --area-label candidate_v2 --reference-daily data/shared/era5/pilot_2020_08/era5_tmax_daily_europe_2020_08.csv`, then review `reference_comparison.csv` and `quality_report.json`.
