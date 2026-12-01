"""Export the project's ERA5 August 2020 Tmax data to CSV.

Uses the MySQL database described in PR #35, or converts an already
exported MySQL TSV file. It does NOT turn SQL query text into observations.
"""

import argparse
import csv
import os
from pathlib import Path


DAILY_FIELDS = ['date', 'valid_cells', 'weighted_mean_tmax_c', 'maximum_tmax_c']
GRID_FIELDS = ['observation_date', 'latitude', 'longitude', 'tmax_c']


def convert_tsv(input_file, output_file):
    """Convert a tab-separated MySQL SELECT result to a proper CSV file."""
    with open(input_file, 'r', encoding='utf-8-sig', newline='') as source:
        reader = csv.reader(source, delimiter='\t')
        rows = iter(reader)
        header = next(rows, None)
        if not header or len(header) < 2 or len(set(header)) != len(header):
            raise ValueError('Input needs a SQL result header and at least two columns')
        output_file = Path(output_file)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        count = 0
        with open(output_file, 'w', encoding='utf-8', newline='') as target:
            writer = csv.writer(target)
            writer.writerow(header)
            for row in rows:
                if len(row) != len(header):
                    raise ValueError('Found a row with a different number of columns')
                writer.writerow(['' if value == 'NULL' else value for value in row])
                count += 1
    return count


def export_from_mysql(dataset_id, output_dir, include_grid):
    # Install mysql-connector-python and set DB_HOST, DB_NAME, DB_USER,
    # DB_PASSWORD, and optionally DB_PORT before running this mode.
    try:
        import mysql.connector
    except ImportError as error:
        raise SystemExit('Install mysql-connector-python to export directly from MySQL') from error

    needed = ['DB_HOST', 'DB_NAME', 'DB_USER', 'DB_PASSWORD']
    missing = [key for key in needed if not os.getenv(key)]
    if missing:
        raise ValueError('Missing database environment variables: ' + ', '.join(missing))

    db = mysql.connector.connect(
        host=os.environ['DB_HOST'],
        port=int(os.getenv('DB_PORT', '3306')),
        database=os.environ['DB_NAME'],
        user=os.environ['DB_USER'],
        password=os.environ['DB_PASSWORD'],
    )
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    try:
        cursor = db.cursor()
        cursor.execute('''
            SELECT dataset_name, variable_name, statistic_type
            FROM datasets WHERE dataset_id = %s
        ''', (dataset_id,))
        metadata = cursor.fetchone()
        cursor.close()
        if not metadata:
            raise ValueError('Dataset ID not found in the database')
        name, variable, statistic = metadata
        if 'candidate_v2' not in name or variable != 't2m' or statistic != 'daily_maximum':
            raise ValueError('This script requires the August candidate_v2 daily Tmax dataset')

        # SQL performs the geographic area weighting, matching PR #35.
        daily_sql = '''
            SELECT DATE_FORMAT(t.observation_date, '%Y-%m-%d') AS date,
                   COUNT(*) AS valid_cells,
                   ROUND(SUM(t.temperature_c * COS(RADIANS(g.latitude))) /
                         SUM(COS(RADIANS(g.latitude))), 3) AS weighted_mean_tmax_c,
                   ROUND(MAX(t.temperature_c), 3) AS maximum_tmax_c
            FROM daily_temperatures AS t
            JOIN grid_cells AS g ON g.grid_cell_id = t.grid_cell_id
            WHERE t.dataset_id = %s
              AND t.observation_date BETWEEN '2020-08-01' AND '2020-08-31'
            GROUP BY t.observation_date
            ORDER BY t.observation_date
        '''
        cursor = db.cursor()
        cursor.execute(daily_sql, (dataset_id,))
        daily = cursor.fetchall()
        cursor.close()
        if len(daily) != 31:
            raise ValueError(f'Expected 31 days, got {len(daily)}')
        if any(int(row[1]) <= 0 or row[2] is None or row[3] is None for row in daily):
            raise ValueError('Invalid/missing daily temperature values')

        summary = output_dir / 'tmax_2020_08_candidate_v2.csv'
        with open(summary, 'w', encoding='utf-8', newline='') as file:
            writer = csv.writer(file)
            writer.writerow(DAILY_FIELDS)
            writer.writerows(daily)
        print(f'Saved: {summary} ({len(daily)} dates)')

        if include_grid:
            # Unbuffered cursor + fetchmany avoids loading hundreds of
            # thousands of daily observations into RAM at once.
            grid_sql = '''
                SELECT DATE_FORMAT(t.observation_date, '%Y-%m-%d'),
                       g.latitude, g.longitude, t.temperature_c
                FROM daily_temperatures AS t
                JOIN grid_cells AS g ON g.grid_cell_id = t.grid_cell_id
                WHERE t.dataset_id = %s
                  AND t.observation_date BETWEEN '2020-08-01' AND '2020-08-31'
                ORDER BY t.observation_date, g.latitude, g.longitude
            '''
            grid_path = output_dir / 'era5_tmax_gridcells_2020_08_candidate_v2.csv'
            cursor = db.cursor(buffered=False)
            try:
                cursor.execute(grid_sql, (dataset_id,))
                count = 0
                with open(grid_path, 'w', encoding='utf-8', newline='') as file:
                    writer = csv.writer(file)
                    writer.writerow(GRID_FIELDS)
                    while True:
                        batch = cursor.fetchmany(5000)
                        if not batch:
                            break
                        writer.writerows(batch)
                        count += len(batch)
            finally:
                cursor.close()
            expected = sum(int(row[1]) for row in daily)
            if count != expected:
                raise ValueError(f'Grid export count {count} differs from daily total {expected}')
            print(f'Saved: {grid_path} ({count} rows)')
    finally:
        db.close()


def main():
    parser = argparse.ArgumentParser(description='Export ERA5 daily temperatures to CSV')
    sub = parser.add_subparsers(dest='mode', required=True)

    mysql = sub.add_parser('mysql', help='Query the project MySQL database')
    mysql.add_argument('--dataset-id', type=int, default=2)
    mysql.add_argument('--output-dir', default='data/processed')
    mysql.add_argument('--include-grid', action='store_true')

    tsv = sub.add_parser('tsv', help='Convert an exported SQL query result from TSV to CSV')
    tsv.add_argument('input')
    tsv.add_argument('output')

    args = parser.parse_args()
    if args.mode == 'mysql':
        export_from_mysql(args.dataset_id, args.output_dir, args.include_grid)
    else:
        rows = convert_tsv(args.input, args.output)
        print(f'Converted {rows} rows to {args.output}')


if __name__ == '__main__':
    main()
