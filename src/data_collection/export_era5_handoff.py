"""Export validated ERA5 pilot observations for team handoff."""

import csv
import gzip
import shutil
from pathlib import Path

from src.data_collection.import_era5_monthly import connect_database

DATASET_ID = 2
EXPECTED_ROWS = 710_024
OUTPUT_DIR = Path("data/shared/era5/pilot_2020_08")

GRID_FILE = OUTPUT_DIR / "era5_tmax_grid_europe_2020_08.csv.gz"
SUMMARY_FILE = OUTPUT_DIR / "era5_tmax_daily_europe_2020_08.csv"

SOURCE_SUMMARY = Path(
    "data/processed/tmax_2020_08_candidate_v2.csv"
)


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    if GRID_FILE.exists() or SUMMARY_FILE.exists():
        raise FileExistsError(
            "Handoff output already exists. Review it before replacing."
        )

    if not SOURCE_SUMMARY.is_file():
        raise FileNotFoundError(SOURCE_SUMMARY)

    connection = connect_database()

    try:
        cursor = connection.cursor()

        cursor.execute(
            """
            SELECT dataset_name, variable_name, statistic_type
            FROM datasets
            WHERE dataset_id = %s
            """,
            (DATASET_ID,),
        )

        metadata = cursor.fetchone()

        if metadata is None:
            raise ValueError("Dataset not found")

        name, variable, statistic = metadata

        if (
            "candidate_v2" not in name
            or variable != "t2m"
            or statistic != "daily_maximum"
        ):
            raise ValueError(
                f"Unexpected dataset metadata: {metadata}"
            )

        cursor.execute(
            """
            SELECT COUNT(*),
                   COUNT(DISTINCT observation_date),
                   COUNT(DISTINCT grid_cell_id),
                   MIN(observation_date),
                   MAX(observation_date)
            FROM daily_temperatures
            WHERE dataset_id = %s
            """,
            (DATASET_ID,),
        )

        count, days, cells, first, last = cursor.fetchone()

        print("Dataset:", name)
        print("Observations:", count)
        print("Days:", days)
        print("Grid cells:", cells)

        if (
            count != EXPECTED_ROWS
            or days != 31
            or cells != 22_904
            or str(first) != "2020-08-01"
            or str(last) != "2020-08-31"
        ):
            raise ValueError("Database coverage validation failed")

        cursor.close()

        stream = connection.cursor(buffered=False)

        stream.execute(
            """
            SELECT
                t.observation_date,
                g.latitude,
                g.longitude,
                t.temperature_c
            FROM daily_temperatures AS t
            JOIN grid_cells AS g
              ON g.grid_cell_id = t.grid_cell_id
            WHERE t.dataset_id = %s
            ORDER BY
                t.observation_date,
                g.latitude,
                g.longitude
            """,
            (DATASET_ID,),
        )

        rows = 0

        with gzip.open(
            GRID_FILE, "wt", encoding="utf-8", newline=""
        ) as file:
            writer = csv.writer(file)

            writer.writerow(
                ["date", "latitude", "longitude", "tmax_c"]
            )

            for date, latitude, longitude, temperature in stream:
                writer.writerow(
                    [date, latitude, longitude, temperature]
                )
                rows += 1

        stream.close()

        if rows != EXPECTED_ROWS:
            GRID_FILE.unlink()
            raise ValueError(
                f"Exported {rows} rows; expected {EXPECTED_ROWS}"
            )

        shutil.copy2(SOURCE_SUMMARY, SUMMARY_FILE)

        print("EXPORT PASS")
        print("Grid observations:", rows)
        print("Grid file:", GRID_FILE)
        print("Summary file:", SUMMARY_FILE)

    finally:
        connection.close()


if __name__ == "__main__":
    main()
