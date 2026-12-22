"""Self-contained plotting tests that do not depend on merging PR #35."""

import gzip
import tempfile
import unittest
from pathlib import Path

import pandas as pd
from src.visualization.plot_era5_tmax import load_daily, generate_figures
from src.visualization.plot_era5_grid import load_grid, draw_grid_figures


class PlotTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder = Path(self.temp.name)

    def test_daily_charts(self):
        dates = pd.date_range('2020-08-01', periods=31)
        frame = pd.DataFrame({
            'date': dates.strftime('%Y-%m-%d'),
            'valid_cells': [2]*31,
            'weighted_mean_tmax_c': [22+i/10 for i in range(31)],
            'maximum_tmax_c': [37+i/10 for i in range(31)],
        })
        file = self.folder/'synthetic_daily.csv'
        frame.to_csv(file, index=False)
        files = generate_figures(load_daily(file), self.folder/'daily')
        self.assertEqual(len(files), 8)
        self.assertTrue(all(x.stat().st_size>1000 for x in files))

    def test_grid_compressed_maps(self):
        frame = pd.DataFrame({
            'date': ['2020-08-01','2020-08-01','2020-08-02','2020-08-02'],
            'latitude': [40,45,40,45],
            'longitude': [1,2,1,2],
            'tmax_c': [25,28,26,27]
        })
        file = self.folder/'synthetic_grid.csv.gz'
        with gzip.open(file, 'wt', encoding='utf-8') as stream:
            frame.to_csv(stream, index=False)
        files = draw_grid_figures(load_grid(file), self.folder/'grid')
        self.assertEqual(len(files), 6)
        self.assertTrue(all(x.stat().st_size>1000 for x in files))


if __name__ == '__main__':
    unittest.main()
