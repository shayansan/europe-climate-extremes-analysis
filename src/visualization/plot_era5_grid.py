"""Student 3: grid-cell distribution and spatial plots from ERA5 CSV or CSV.GZ.

Each dot is an ERA5 selected grid-cell location, not a country border.
Do not interpret August 2020 maps as a long-term climate trend.
"""

import argparse
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

DEFAULT_INPUT = 'data/shared/era5/pilot_2020_08/era5_tmax_grid_europe_2020_08.csv.gz'
DEFAULT_OUTPUT = 'results/figures/august_2020_grid'


def load_grid(path):
    df = pd.read_csv(path)  # Pandas reads .csv.gz without manual unzipping.
    if 'observation_date' in df.columns and 'date' not in df.columns:
        df = df.rename(columns={'observation_date': 'date'})
    if 'temperature_c' in df.columns and 'tmax_c' not in df.columns:
        df = df.rename(columns={'temperature_c': 'tmax_c'})
    required = ['date', 'latitude', 'longitude', 'tmax_c']
    if not set(required).issubset(df.columns):
        raise ValueError('Grid CSV needs: ' + ', '.join(required))
    df = df[required].copy()
    df['date'] = pd.to_datetime(df['date'], format='%Y-%m-%d', errors='coerce')
    for col in required[1:]:
        df[col] = pd.to_numeric(df[col], errors='coerce')
    if df[required].isna().any().any():
        raise ValueError('Missing date, coordinates or temperatures')
    if df.duplicated(['date', 'latitude', 'longitude']).any():
        raise ValueError('Duplicate date-coordinate observations')
    if not df['latitude'].between(-90, 90).all() or not df['longitude'].between(-180, 180).all():
        raise ValueError('Invalid latitude/longitude')
    if not df['tmax_c'].between(-100, 70).all():
        raise ValueError('Unrealistic temperature; check units')
    return df


def draw_grid_figures(df, output_dir, days=None):
    out = Path(output_dir)
    out.mkdir(parents=True, exist_ok=True)
    dates = pd.DatetimeIndex(df.date.unique()).sort_values()
    if days is None:
        days = [dates[0], dates[len(dates)//2], dates[-1]]
    else:
        days = [pd.Timestamp(text) for text in days]
    # One common scale across dates permits comparison.
    low = float(df.tmax_c.quantile(.01))
    high = float(df.tmax_c.quantile(.99))
    figures = []

    for day in days:
        subset = df.loc[df.date.eq(day)]
        if subset.empty:
            raise ValueError(f'Date {day:%Y-%m-%d} is not in the file')
        fig, ax = plt.subplots(figsize=(11,6))
        scatter = ax.scatter(subset.longitude, subset.latitude, c=subset.tmax_c,
                             cmap='coolwarm', vmin=low, vmax=high,
                             s=3, marker='s', linewidths=0, rasterized=True)
        fig.colorbar(scatter, ax=ax, label='Grid-cell daily Tmax (°C)')
        ax.set_title(f'Selected European ERA5 grid cells — {day:%Y-%m-%d}\n'
                     'Provisional candidate_v2 study area')
        ax.set_xlabel('Longitude (°E)'); ax.set_ylabel('Latitude (°N)')
        ax.set_aspect('equal', adjustable='box')
        ax.grid(alpha=.2)
        fig.tight_layout()
        file=out/f'map_grid_tmax_{day:%Y_%m_%d}.png'
        fig.savefig(file,dpi=170)
        plt.close(fig)
        figures.append(file)

    grouped=df.groupby('date')['tmax_c']
    values=[group.to_numpy() for _,group in grouped]
    labels=[date.strftime('%d') for date in grouped.groups]
    fig,ax=plt.subplots(figsize=(12,5.2))
    ax.boxplot(values,showfliers=False,widths=.5)
    ax.set_xticks(np.arange(1,len(labels)+1)[::2],labels[::2])
    ax.set_title('Daily distribution of grid-cell Tmax — August 2020')
    ax.set_xlabel('Day of August');ax.set_ylabel('Grid-cell Tmax (°C)')
    ax.grid(axis='y',alpha=.3)
    fig.tight_layout()
    file=out/'gridcell_daily_boxplots.png'
    fig.savefig(file,dpi=170);plt.close(fig);figures.append(file)

    fig,ax=plt.subplots(figsize=(10,5))
    ax.hist(df.tmax_c,bins=65)
    ax.set_title('All observed August grid-cell daily Tmax')
    ax.set_xlabel('Grid-cell daily Tmax (°C)')
    ax.set_ylabel('Number of grid-cell days')
    fig.tight_layout()
    file=out/'gridcell_all_observations_histogram.png'
    fig.savefig(file,dpi=170);plt.close(fig);figures.append(file)

    coordinates=df[['latitude','longitude']].drop_duplicates()
    fig,ax=plt.subplots(figsize=(10,6))
    ax.scatter(coordinates.longitude,coordinates.latitude,s=2,marker='s',
               linewidths=0,color='#3f5c80',rasterized=True)
    ax.set_title('ERA5 candidate_v2 pilot — selected grid-cell locations')
    ax.set_xlabel('Longitude (°E)');ax.set_ylabel('Latitude (°N)')
    ax.set_aspect('equal',adjustable='box')
    fig.tight_layout()
    file=out/'gridcell_study_area_coverage.png'
    fig.savefig(file,dpi=170);plt.close(fig);figures.append(file)
    return figures


def main():
    parser=argparse.ArgumentParser(description='Spatial plots from ERA5 grid-level CSV.GZ')
    parser.add_argument('--input',default=DEFAULT_INPUT)
    parser.add_argument('--output-dir',default=DEFAULT_OUTPUT)
    parser.add_argument('--dates',default=None,
                        help='Comma-separated dates: 2020-08-01,2020-08-07,2020-08-31')
    args=parser.parse_args()
    df=load_grid(args.input)
    days=args.dates.split(',') if args.dates else None
    files=draw_grid_figures(df,args.output_dir,days)
    print(f'Created {len(files)} grid-level figures from {len(df):,} observations')


if __name__ == '__main__':
    main()
