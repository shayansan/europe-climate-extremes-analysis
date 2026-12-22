# Student 3 processing code — test results

Tested in the container environment on December 6, 2026 using **pandas 2.2.3** and **NumPy 2.3.5**.

## Automated tests (16 / 16 passed)

- Full August 31-day example, summary statistics, rolling 7-day average and month/year completeness.
- Quarantine invalid rows (dates, units/physical range, temperature order and negative grid-cell count).
- Reject conflicting duplicate keys; remove harmless exact duplicate keys.
- Do not interpolate a missing observation date.
- Cosine-latitude weighted mean using independent hand-calculated two-cell example.
- Daily grid-cell-level quantiles versus regional daily means.
- Detect changed grid-cell membership even if daily row counts are the same.
- Separate supplied regional groups rather than pooling them.
- Distinguish partial spatial coverage from complete temporal coverage.
- Leap-year validation: full 366-day year, 12 months and 1 complete annual mean.
- Reject multiple `dataset_id` values instead of silently mixing datasets/masks.
- Reject Tmean incorrectly labeled as Tmax.
- Quarantine bad latitude and missing grid temperatures.
- Compare grid-derived daily results with an independent reference daily CSV; fail on mismatches.
- Check mean, median, and sample standard deviation against the repository's **synthetic** PR #36 example CSV using Python's independent `statistics` library.
- Filter dates and regions; refuse a study-area label that contradicts source metadata.

## Synthetic scale test

Generated **710,024 fictitious grid-cell rows** (22,904 cells × 31 dates). Run as a temporary test, not uploaded as ERA5 observations.

- Read and cleaned: 710,024 observations.
- Rejected: 0. Duplicate keys: 0.
- Produced: 31 daily summaries, 1 complete month, 0 complete years.
- Consistent cell membership: True.
- First-day weighted temperature: matched a separately calculated NumPy weighted mean to within 1e-10 °C.
- Outputs included audit report, yearly/monthly tables, and cell-distribution statistics.
- Measured run time approximately 2.83 seconds in the test container; this is **not** a performance guarantee for a user's machine.

## Real dataset validation

The connected GitHub repository does **not** contain the complete real August 2020 CSV. Real-data validation is pending the contributor's processed CSV / MySQL export described in PR #35 / PR #38. The GitHub-sourced test file in this package is intentionally named `github_sample_heat_indicators_SYNTHETIC.csv` to prevent confusion.

The scientific geographic `candidate_v2` mask is provisional, and the script does not check the mask geometry itself.


## Update — December 22, 2026

- The test referencing the deleted `github_sample_heat_indicators_SYNTHETIC.csv` was replaced with a test using the synthetic August fixture already present in the branch.
- Added a test against the **real published PR #35 August 2020 daily summary** (31 valid days, 22,904 cells per day, mean 22.769 °C, max grid-cell Tmax 42.454 °C).
- **17 analysis tests passed locally** with the updated fixture and script.
- All 31 real daily records were accepted by Pandas with zero rejected records, one complete month, and no complete year.
- The 710,024-row real grid-level compressed CSV still requires an end-to-end rerun to validate coordinates and per-day weighting independently.
- Methodology and plotting outputs should be treated as provisional pending approval of the `candidate_v2` European study-area mask.
