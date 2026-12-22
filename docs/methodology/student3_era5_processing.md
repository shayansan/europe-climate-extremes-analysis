# Student 3 — ERA5 Tmax data cleaning and descriptive statistics

This package is for the University of Messina **Europe Climate Extremes Analysis** project. It works with the CSV schemas documented in GitHub **PR #35** (ERA5 pilot) and **PR #38** (database-to-CSV exporter). It is designed to accompany the existing Matplotlib charts in **PR #37**.

## What the program does

- Reads a **daily regional summary CSV** or an **observation-level grid-cell CSV**.
- Checks ISO dates, missing or non-numeric values, coordinate bounds, extreme implausibility (`-100` to `70` °C screening range), positive grid counts, and maximum-vs-mean consistency.
- Saves invalid observations in `rejected_rows.csv` with reasons, without filling them with invented temperatures. Removes identical duplicate observation keys. Stops if duplicate keys have contradictory temperatures.
- Supports filtering by `--start-date`, `--end-date` and an already-existing `--region` column.
- When given grid-cell observations **already selected using a documented study-area mask**, computes cosine(latitude)-weighted daily mean of grid-cell **Tmax**, maximum grid-cell Tmax, and unweighted cell-level distributions. Flags changing grid-cell membership.
- Calculates count, mean, median, sample standard deviation (`ddof=1`), min, max and quantiles 5%, 25%, 50%, 75%, 95% (plus IQR) across **daily regional values**.
- Creates **monthly** and **annual** summaries with calendar completeness and optional per-day expected cell counts. Does **not** produce a misleading complete-year average from a single month.
- Creates a gap-aware 7-day moving mean: no interpolation across missing dates.
- Produces CSV results that can be opened in **Excel** and a JSON quality report.
- Optional cross-check of grid-level calculations against an independently exported daily summary (`--reference-daily`).

## Installation

Place the Python file in:

`src/data_processing/student3_era5_analysis.py`

Install packages in your local Python environment:

```bash
python -m pip install pandas numpy
```

The script uses only Pandas, NumPy and Python standard-library modules.

## Example A — PR #35's August 2020 daily summary

The real daily CSV is now published in PR #35 (9 December 2026) at `data/shared/era5/pilot_2020_08/era5_tmax_daily_europe_2020_08.csv`, on branch `feature/era5-pipeline-cli`.

Run from the root of your GitHub project:

```bash
python src/data_processing/student3_era5_analysis.py \
  --input data/shared/era5/pilot_2020_08/era5_tmax_daily_europe_2020_08.csv \
  --format daily \
  --area-label candidate_v2 \
  --expected-cells 22904 \
  --output-dir data/processed/student3_august2020
```

On Windows PowerShell, enter this on **one line**, removing the backslashes.

PR #35 reports **31 days**, **22,904 cells per day**, monthly mean of daily weighted Tmax **about 22.769 °C**, highest grid-cell Tmax **about 42.454 °C**. Use these as cross-checks, not values to manually enter.

## Example B — PR #38's observation-level grid-cell CSV

Once the corresponding **real** grid-cell export is available, run:

```bash
python src/data_processing/student3_era5_analysis.py \
  --input data/processed/era5_tmax_gridcells_2020_08_candidate_v2.csv \
  --format grid \
  --area-label candidate_v2 \
  --expected-cells 22904 \
  --reference-daily data/shared/era5/pilot_2020_08/era5_tmax_daily_europe_2020_08.csv \
  --output-dir data/processed/student3_august2020_grid
```

The grid-cell file should have `observation_date,latitude,longitude,tmax_c` columns (or `temperature_c` instead of `tmax_c`). The SQL query handoff from PR #31 also includes additional metadata columns; they are preserved in cleaned grid-cell output.

`--expected-cells` applies **per region**. Do not set `22904` for an individual North/South region, because it is the entire August candidate-v2 pilot count.

## Example C — test safely before receiving actual ERA5

Run this sample, which is **SYNTHETIC**, not a scientific climate observation:

```bash
python src/data_processing/student3_era5_analysis.py \
  --input tests/SYNTHETIC_august_2020_daily.csv \
  --format daily \
  --area-label synthetic_test_mask \
  --expected-cells 4 \
  --output-dir data/processed/student3_synthetic_demo
```

The example contains 31 dates, four fictional valid cells each day, and a known daily weighted Tmax average of **23.6 °C**. The resulting annual complete-year mean must be blank.

## Output files

| Name | Description |
|---|---|
| `cleaned_daily_tmax.csv` | One row per region/date, weighted mean, daily highest Tmax, valid cells, daily coverage, seven-day moving mean |
| `descriptive_statistics_tmax.csv` | Overall count, mean, median, standard deviation, min/max, quantiles and IQR for daily regional values |
| `monthly_summary_tmax.csv` | Available-day statistics, calendar-day completeness, quantiles, plus complete-month mean when verified |
| `annual_summary_tmax.csv` | Available-day statistics, calendar completeness, and **blank complete-year mean** for partial years |
| `rejected_rows.csv` | Invalid rows and their rejection reasons; left empty except the header if none are rejected |
| `quality_report.json` | Data source, row counts, data-quality decisions, missing dates, geographic warnings |
| `cleaned_gridcell_tmax.csv` | Cleaned individual grid-cell observations; **grid input only** |
| `daily_gridcell_distribution_tmax.csv` | Grid-cell-level median, standard deviation, quantiles, min/max; **grid input only** |
| `reference_comparison.csv` | Computed-vs-independent daily CSV difference; **if `--reference-daily` is supplied** |

**Important difference:** Quantiles of daily regional means are **not** quantiles of individual grid-cell temperatures. Both are supported, but in separate files. The reported `weighted_mean_tmax_c` is the area-weighted average of **grid-cell daily maximum temperature**, *not* ERA5 daily average air temperature (`Tmean`).

A full monthly mean is only populated when all calendar days and the specified expected cell count are present; grid input also requires consistent cell membership. For a daily summary with correct per-day counts, the exact cell membership cannot be checked, so that remains a scientific caveat. `ready_for_period_analysis` means basic coverage checks passed, **not** that the final geographic mask has been approved.

## Run automated tests

Put the test code under `tests/` and keep `github_sample_heat_indicators_SYNTHETIC.csv` beside the test script.

```bash
python -m unittest discover -s tests -p 'test_student3_era5_analysis.py' -v
```

The tests include validation of calculations against the real **GitHub file** `sample_heat_indicators.csv` from the PR #36 branch, which is a **synthetic statistical teaching example**. It is not a real ERA5 observation series and is not accepted as a real ERA5 input by the daily/grid pipeline.

## Limitations and scientific responsibilities

- Input already must be **°C**, not Kelvin. Do not auto-convert suspicious values without checking the source metadata.
- The script does **not** download ERA5, access MySQL, select countries, or apply a European polygon mask. It processes Student 1's exports. The provisional `candidate_v2` mask must be approved before long-run comparisons.
- A CSV without a region column is grouped under `all_selected_cells`, **not** automatically identified as Europe.
- A regional CSV requires Student 1 to assign defensible region labels first. Avoid inventing North/South splits.
- July's and August's current masks are different. Do not combine their regional statistics as if they were measured over the same geography.
- A monthly daily-average summary is insufficient for detecting local multi-day heatwaves or GEV annual maxima; Student 5 will eventually need grid-level history.
- Output `.csv` data and `.json` reports under `data/processed/` are excluded by the current GitHub `.gitignore`; commit the **code, tests and documentation** first, not massive datasets.
- This pipeline has passed unit tests and a **710,024-row synthetic stress test**. A run against real August ERA5 CSV data cannot be claimed until Student 1 supplies the file.

## Recommended GitHub files

- `src/data_processing/student3_era5_analysis.py` — main code
- `tests/test_student3_era5_analysis.py` — automated tests
- `tests/github_sample_heat_indicators_SYNTHETIC.csv` — synthetic fixture copied from PR #36 branch (optional; keep label)
- `tests/SYNTHETIC_august_2020_daily.csv` — small controlled test fixture (optional)
- `tests/SYNTHETIC_august_2020_gridcells.csv` — small controlled grid fixture (optional)
- `docs/methodology/student3_era5_processing.md` — this document

Related GitHub work: PRs [#35](https://github.com/shayansan/europe-climate-extremes-analysis/pull/35), [#37](https://github.com/shayansan/europe-climate-extremes-analysis/pull/37) and [#38](https://github.com/shayansan/europe-climate-extremes-analysis/pull/38); issues [#10](https://github.com/shayansan/europe-climate-extremes-analysis/issues/10), [#11](https://github.com/shayansan/europe-climate-extremes-analysis/issues/11), [#12](https://github.com/shayansan/europe-climate-extremes-analysis/issues/12).


## December 22, 2026: Real ERA5 update

The 31-day August 2020 CSV was published in PR #35 on December 9, 2026. **It is on PR #35's feature branch, not yet main**. Student 3's code has been run successfully against the published daily CSV, accepting all 31 observations with zero rejections. Mean regional weighted daily Tmax: **22.768774 °C**, median **22.338 °C**, sample standard deviation **1.471262 °C**, highest grid-cell Tmax **42.454 °C**, complete August month but no complete year. The test suite now uses the real 31-day fixture and no longer expects the previously deleted synthetic PR #36 CSV.

The full 710,024-row compressed grid-cell file is also published at `data/shared/era5/pilot_2020_08/era5_tmax_grid_europe_2020_08.csv.gz` in PR #35; to validate grid-level outputs, run the script with `--format grid --expected-cells 22904 --area-label candidate_v2 --reference-daily data/shared/era5/pilot_2020_08/era5_tmax_daily_europe_2020_08.csv`. This compressed-file validation is still required; no physical land-sea mask is finalized.
