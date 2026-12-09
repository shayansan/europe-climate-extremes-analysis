# ERA5 Europe — August 2020 Pilot Dataset

## Source
ECMWF / Copernicus Climate Data Store
Product: ERA5 single-levels daily statistics
Variable: 2m air temperature (t2m)
Statistic: Daily maximum
Period: 2020-08-01 to 2020-08-31
Timezone: UTC

## Geographic coverage
Geographic Europe candidate_v2 (provisional).
Spatial coverage is defined by the project polygon mask.
The land-sea mask has not yet been applied separately.

## Files

### era5_tmax_grid_europe_2020_08.csv.gz
Grid-level daily maximum temperature observations.

Columns:
- date: observation date (YYYY-MM-DD)
- latitude: decimal degrees north
- longitude: decimal degrees east
- tmax_c: daily maximum 2m temperature in Celsius

Expected: 710,024 records, 22,904 cells, 31 days.

### era5_tmax_daily_europe_2020_08.csv
Daily regional summary.

Columns:
- date
- valid_cells
- weighted_mean_tmax_c
- maximum_tmax_c

The weighted mean uses cosine-of-latitude weights.

## Limitations
This is a validated pilot for software development and
exploratory analysis, not the complete historical dataset.

Tmean is not included.
The geographic scope remains provisional.
Do not estimate long-term trends or climate return periods
from this one-month dataset.
