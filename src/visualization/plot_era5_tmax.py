"""Student 3: plot daily regional ERA5 Tmax data (Pandas, NumPy, Matplotlib).

Input is the real August 2020 *daily summary* released in PR #35. The
weighted regional mean of daily grid-cell Tmax is NOT daily mean Tmean.
The project geographical mask candidate_v2 is provisional.
"""

import argparse
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

DEFAULT_INPUT = 'data/shared/era5/pilot_2020_08/era5_tmax_daily_europe_2020_08.csv'
DEFAULT_OUTPUT = 'results/figures/august_2020'


def load_daily(path):
    df = pd.read_csv(path)
    expected = ['date', 'valid_cells', 'weighted_mean_tmax_c', 'maximum_tmax_c']
    missing = [c for c in expected if c not in df.columns]
    if missing:
        raise ValueError(f'Missing columns: {missing}')
    df = df[expected].copy()
    df['date'] = pd.to_datetime(df['date'], errors='raise', format='%Y-%m-%d')
    for col in expected[1:]:
        df[col] = pd.to_numeric(df[col], errors='raise')
    if df.isna().any().any():
        raise ValueError('Missing date or temperature values')
    if df['date'].duplicated().any():
        raise ValueError('Duplicate dates')
    if (df['valid_cells'] <= 0).any():
        raise ValueError('Grid-cell counts must be positive')
    if (df['maximum_tmax_c'] + 0.005 < df['weighted_mean_tmax_c']).any():
        raise ValueError('A grid-cell maximum is smaller than the weighted mean')
    return df.sort_values('date').reset_index(drop=True)


def save_plot(folder, filename):
    plt.tight_layout()
    plt.savefig(folder / filename, dpi=170)
    plt.close()


def generate_figures(df, output_dir):
    folder = Path(output_dir)
    folder.mkdir(parents=True, exist_ok=True)
    dates = df['date']
    weighted = df['weighted_mean_tmax_c']
    maxima = df['maximum_tmax_c']
    cells = df['valid_cells']
    month_name = (dates.dt.strftime('%B %Y').iloc[0]
                  if len(dates.dt.to_period('M').unique()) == 1
                  else 'available dates')

    plt.figure(figsize=(10, 4.8))
    plt.plot(dates, weighted, marker='o', markersize=3)
    plt.title(f'Regional weighted mean of grid-cell daily Tmax — {month_name}')
    plt.xlabel('Date'); plt.ylabel('Temperature (°C)'); plt.grid(alpha=.35)
    plt.gcf().autofmt_xdate(); save_plot(folder, '01_weighted_tmax.png')

    plt.figure(figsize=(10, 4.8))
    plt.plot(dates, maxima, marker='o', markersize=3)
    plt.title(f'Highest grid-cell daily Tmax — {month_name}')
    plt.xlabel('Date'); plt.ylabel('Temperature (°C)'); plt.grid(alpha=.35)
    plt.gcf().autofmt_xdate(); save_plot(folder, '02_highest_tmax.png')

    plt.figure(figsize=(10, 4.8))
    plt.plot(dates, weighted, label='Regional weighted mean of Tmax')
    plt.plot(dates, maxima, label='Highest grid-cell Tmax')
    plt.title(f'Regional mean vs hottest grid cell — {month_name}')
    plt.xlabel('Date'); plt.ylabel('Temperature (°C)')
    plt.legend(); plt.grid(alpha=.35)
    plt.gcf().autofmt_xdate(); save_plot(folder, '03_comparison.png')

    # Missing calendar dates become NaN, so rolling averages do not bridge gaps.
    series = df.set_index('date')['weighted_mean_tmax_c'].asfreq('D')
    rolling = series.rolling(7, min_periods=7).mean()
    plt.figure(figsize=(10, 4.8))
    plt.plot(series.index, series, label='Daily weighted mean', alpha=.5)
    plt.plot(rolling.index, rolling, label='7-calendar-day rolling mean', linewidth=2)
    plt.title(f'Short-term variation of regional Tmax — {month_name}')
    plt.xlabel('Date'); plt.ylabel('Temperature (°C)')
    plt.legend(); plt.grid(alpha=.35)
    plt.gcf().autofmt_xdate(); save_plot(folder, '04_seven_day_average.png')

    plt.figure(figsize=(9, 5))
    plt.hist(weighted, bins=min(9, max(3, len(df)//3)), edgecolor='black')
    plt.title(f'Distribution of daily regional weighted Tmax — {month_name}')
    plt.xlabel('Regional weighted mean of daily Tmax (°C)')
    plt.ylabel('Number of observed days')
    save_plot(folder, '05_histogram.png')

    plt.figure(figsize=(10, 4.8))
    plt.plot(dates, cells, marker='o', markersize=4)
    plt.title(f'Available selected grid cells by day — {month_name}')
    plt.xlabel('Date'); plt.ylabel('Valid grid cells')
    plt.grid(alpha=.35)
    plt.gcf().autofmt_xdate(); save_plot(folder, '06_grid_cells.png')

    plt.figure(figsize=(10, 4.8))
    plt.bar(dates, maxima - weighted, width=.8)
    plt.title(f'Highest grid-cell Tmax minus regional weighted Tmax — {month_name}')
    plt.xlabel('Date'); plt.ylabel('Difference (°C)')
    plt.grid(axis='y', alpha=.3)
    plt.gcf().autofmt_xdate(); save_plot(folder, '07_hotspot_gap.png')

    # PR #34 methodology illustration for July 1 only, not a time trend.
    names = ['Full bounding box', 'Geographic mask', 'Mask + latitude weights']
    values = [18.724, 22.051, 23.271]
    plt.figure(figsize=(9, 5))
    bars = plt.bar(names, values)
    for bar, value in zip(bars, values):
        plt.text(bar.get_x()+bar.get_width()/2, value+.22, f'{value:.3f}', ha='center')
    plt.ylim(0, 27)
    plt.title('July 1, 2020 — geographic selection and weighting (PR #34)')
    plt.ylabel('Mean of grid-cell daily Tmax (°C)')
    plt.xticks(rotation=8)
    save_plot(folder, '08_masking_weighting_july1_methodology.png')
    return sorted(folder.glob('*.png'))


def main():
    parser = argparse.ArgumentParser(description='Plot the ERA5 August daily Tmax pilot')
    parser.add_argument('--input', default=DEFAULT_INPUT)
    parser.add_argument('--output-dir', default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    df = load_daily(args.input)
    figures = generate_figures(df, args.output_dir)
    print(f'Saved {len(figures)} figures to {args.output_dir}')
    print(f'Days: {len(df)}, mean of weighted daily Tmax: {df.weighted_mean_tmax_c.mean():.3f} °C')
    print('Provisional geographic mask: this is not a long-term climate trend.')


if __name__ == '__main__':
    main()
