# Student 3: preliminary August 2020 ERA5 Tmax interpretation

**Dataset:** real daily summary published December 9, 2026 in [PR #35](https://github.com/shayansan/europe-climate-extremes-analysis/pull/35). This is a one-month pilot with a provisional European candidate_v2 geographic mask.

## Data-quality findings

The 31 dates from 2020-08-01 to 2020-08-31 are present. Each daily row reports 22,904 selected cells. Our Pandas pipeline accepted all 31 records with zero rejected records and no duplicate dates; the year 2020 remains incomplete. These daily-CSV checks do not independently verify every cell or the final geography.

## Descriptive results

- Mean regional weighted daily Tmax: **22.768774 °C** (about 22.769 °C).
- Median: **22.338 °C**; sample standard deviation: **1.471262 °C**.
- Across-day quantiles q05/q25/q75/q95: **21.1965 / 21.8595 / 23.3115 / 26.020 °C**.
- Highest weighted regional daily Tmax: **26.577 °C** on August 7.
- Lowest weighted regional daily Tmax: **20.829 °C** on August 29.
- Highest single grid-cell Tmax indicated by daily maxima: **42.454 °C** on August 1.

The date of the hottest **regional average** differs from the day with the hottest **individual grid cell**, demonstrating why these metrics must not be conflated. The daily-mean histogram describes 31 regional weighted values, not the underlying 710,024 grid-cell observations.

The July 1 values (18.724, 22.051, 23.271°C) recorded in PR #34 illustrate the effects of masking/weighting in an earlier preliminary geographic selection; they are not July–August trend data.

## Limitations

This one-month sample does NOT establish long-term climate change, annual mean temperatures, heatwave frequency trends, national heatwave counts, or extreme-event return periods. No finalized land-sea mask or consistent multi-year baseline has been approved. The real compressed grid-level dataset remains to be independently cross-checked before spatial-distribution figures are treated as verified outputs.
