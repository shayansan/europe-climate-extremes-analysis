# Student 3 — ERA5 August 2020 plotting

The **real** August 2020 daily pilot data was published in [PR #35](https://github.com/shayansan/europe-climate-extremes-analysis/pull/35) on **December 9, 2026**. It lives on the `feature/era5-pipeline-cli` branch, not yet `main`.

## Inputs

- `data/shared/era5/pilot_2020_08/era5_tmax_daily_europe_2020_08.csv` — 31 daily records, published real ERA5 summary.
- `data/shared/era5/pilot_2020_08/era5_tmax_grid_europe_2020_08.csv.gz` — 710,024 grid-cell daily records (22,904 cells × 31 days), published compressed real ERA5 file.

The observed temperature statistic is **daily maximum** two-metre air temperature (Tmax), converted to Celsius. The weighted mean is calculated across **grid-cell Tmax** values; it is **not** daily mean temperature Tmean. Europe candidate_v2 geographic mask is provisional and not a final land-sea fraction mask.

## Scripts

From the repository root in Python/PowerShell or VS Code:

```powershell
python -m pip install pandas numpy matplotlib
python src/visualization/plot_era5_tmax.py --input data/shared/era5/pilot_2020_08/era5_tmax_daily_europe_2020_08.csv --output-dir results/figures/august_2020
python src/visualization/plot_era5_grid.py --input data/shared/era5/pilot_2020_08/era5_tmax_grid_europe_2020_08.csv.gz --output-dir results/figures/august_2020_grid
```

The first script saves 8 figures: mean daily regional Tmax, maximum grid-cell Tmax, their comparison, gap-safe seven-calendar-day moving mean, histogram across **31 regional daily means**, grid-cell count coverage, peak-minus-regional gap, and July 1 methodology masking/weighting comparison (PR #34).

The second script can save 6 geographic/grid distribution figures: 3 date-specific grid-point temperature plots with a common color scale, grid-cell daily boxplots, all grid-cell-day histogram, and selected-grid study-area footprint. **Points represent ERA5 grid coordinates, not political boundaries or national averages.**

Generated PNGs go under `results/figures/`, which is normally ignored by Git. Upload reviewed figures using GitHub website if the team wants binary figures in the PR.

## Test status

- Real 31-day daily CSV: **8 figure files successfully produced locally** by Student 3 (December 22, 2026).
- Daily mean regional Tmax: **22.768774°C**; median **22.338°C**; sample standard deviation **1.471262°C**; highest individual grid-cell Tmax **42.454°C**.
- Automated plotting tests: **2/2 passed** using synthetic data, including a compressed `.csv.gz` test.
- **Real compressed 710,024-row geographic output is not yet independently verified in this delivery.** The geographic script is implemented and tested with synthetic observations; run it locally after obtaining the published compressed file and check the coordinate/mask details.

## Scientific limitations

Do **not** claim warming trends, annual averages, local heatwave events, return periods or GEV estimates from this one-month pilot. July 2020 preliminary means and August candidate_v2 means are not comparable until both are processed with a single agreed geographical mask.

Related PRs: [#35](https://github.com/shayansan/europe-climate-extremes-analysis/pull/35) data source, [#39](https://github.com/shayansan/europe-climate-extremes-analysis/pull/39) Pandas analysis.
