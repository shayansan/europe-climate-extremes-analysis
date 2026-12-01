# ERA5 daily-temperature CSV handoff

## What was available in GitHub (checked 2026-12-01)

- **PR #35** (`feature/era5-pipeline-cli`) documents the *real* August 2020 ERA5 candidate-v2 Tmax pilot: 31 days, 22,904 selected grid cells and 710,024 observations in a contributor's MySQL database. The source NetCDF and generated daily aggregate CSV have **not** been committed to GitHub. The pilot mask is provisional.
- **PR #34** documents the July 2020 masked daily-temperature CSV, but this CSV is also not committed. July's preliminary study area and August's candidate-v2 area are **different**; don't join their regional averages into a trend.
- **PR #31** contains `003_export_climate_data.sql` for dataset ID 1 (July 2020). **PR #35** contains `era5_august_2020_handoff.sql` for dataset ID 2 (August 2020). These `.sql` files are **queries**, not rows of climate data or SQL `INSERT` dumps; they cannot be converted into populated CSVs without executing the queries against MySQL.
- `feature/statistical-methods-web/docs/methodology/statistical_methods/sample_heat_indicators.csv` is **synthetic example data**, not ERA5 measurements.
- `master/european_heat_summary_july_2020.csv` contains only four regional/year rows (1940 and 2026), so it is **not** a reliable August 2020 daily-temperature data source.

## Official source

Copernicus Climate Data Store (CDS):
https://cds.climate.copernicus.eu/datasets/derived-era5-single-levels-daily-statistics

Dataset: `derived-era5-single-levels-daily-statistics`; variable: 2-metre temperature (`2m_temperature`); daily maximum for Tmax, daily mean for Tmean; UTC time zone. The ERA5 daily-statistics product arrives as NetCDF inside ZIP, **not CSV**. A logged-in CDS account and acceptance of its dataset terms are required to submit downloads.

The `src/pipeline.py` script in PR #35 transforms the daily Tmax NetCDF into the regional daily CSV after applying the provisional geographic mask and latitude weights. Use the same geographic definition for future monthly extracts.

## How to get the CSVs from the existing project database

The file `src/data_collection/export_era5_csv.py` can be used after the database owner grants access through local environment variables (`DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD`). **Never commit credentials or `.env`**.

Install the database driver:

```bash
python -m pip install mysql-connector-python
```

Generate the **31-day file used by PR #37's plots**:

```bash
python src/data_collection/export_era5_csv.py mysql --dataset-id 2
```

Optionally include the **grid-cell observation CSV** (about 710,024 rows for the validated pilot):

```bash
python src/data_collection/export_era5_csv.py mysql --dataset-id 2 --include-grid
```

Outputs (created locally in `data/processed/`):

- `tmax_2020_08_candidate_v2.csv`: `date,valid_cells,weighted_mean_tmax_c,maximum_tmax_c`; 31 dates, ready for `src/visualization/plot_era5_tmax.py` in PR #37.
- `era5_tmax_gridcells_2020_08_candidate_v2.csv`: `observation_date,latitude,longitude,tmax_c`; all available August grid-cell temperatures, for geographical plots.

The importer/exporter relies on `dataset_id = 2` in the contributor's current database. IDs can vary; the exporter checks the dataset name and metadata before exporting.

## If the team has already run an SQL SELECT query

A `.tsv` export made by `mysql --batch --raw` can be converted to CSV without database access:

```bash
python src/data_collection/export_era5_csv.py tsv input_query_results.tsv output.csv
```

The TSV must contain **one query result**, with its header row. Do not feed it a `.sql` script or a file containing the results of several different queries.

## GitHub upload policy

`data/processed/*`, `data/raw/*`, and `results/figures/*` are intentionally ignored by Git. Keep large ERA5 NetCDF downloads and 710k-row observation tables local unless the team explicitly agrees on storage and licensing/provenance.

Only commit validated, small, reproducible derived tables or final figures after the group approves the scientific geography. The August `candidate_v2` study area has **not** been finalized. Avoid committing synthetic samples as real ERA5.

## Checks after exporting

1. The daily CSV must contain 31 chronological dates from `2020-08-01` to `2020-08-31`.
2. PR #35 reports 22,904 grid cells each day, 710,024 observations in the complete pilot.
3. The average of daily regional weighted Tmax reported in PR #35 is about **22.769 °C**; highest selected grid-cell Tmax is about **42.454 °C**.
4. Check whether any difference comes from the provisional mask, dataset version, missing observations, or incorrect dataset ID.

Useful references:

- [PR #35: ERA5 pipeline, August data validation](https://github.com/shayansan/europe-climate-extremes-analysis/pull/35)
- [PR #34: July weighted temperatures](https://github.com/shayansan/europe-climate-extremes-analysis/pull/34)
- [PR #31: SQL data handoff](https://github.com/shayansan/europe-climate-extremes-analysis/pull/31)
- [PR #37: Visualization script](https://github.com/shayansan/europe-climate-extremes-analysis/pull/37)
- [ECMWF daily ERA5 product documentation](https://confluence.ecmwf.int/spaces/CKB/pages/462888259/ERA5+family+post-processed+daily+statistics+documentation)
