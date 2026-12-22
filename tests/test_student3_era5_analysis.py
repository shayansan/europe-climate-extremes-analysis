"""Unit and integration tests using controlled synthetic data.

The GitHub sample file is an explicitly SYNTHETIC teaching dataset, not ERA5.
"""

import json
import statistics
import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

try:
    # Normal layout when uploaded to the GitHub project.
    from src.data_processing.student3_era5_analysis import (
        describe_values, prepare_input, run_pipeline,
    )
except ImportError:
    # Also works when the downloaded package is tested standalone.
    from student3_era5_analysis import (
        describe_values, prepare_input, run_pipeline,
    )


BASE = Path(__file__).parent


def make_august_daily():
    dates = pd.date_range('2020-08-01', periods=31)
    return pd.DataFrame({
        'date': dates.strftime('%Y-%m-%d'),
        'valid_cells': [4] * 31,
        'weighted_mean_tmax_c': [22 + day * 0.1 for day in range(1, 32)],
        'maximum_tmax_c': [37 + day * 0.1 for day in range(1, 32)],
    })


class Student3Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name)

    def write(self, df, name='test.csv'):
        f = self.path / name
        df.to_csv(f, index=False)
        return f

    def run_analysis(self, df, **kwargs):
        input_file = self.write(df)
        report = run_pipeline(input_file, self.path / 'output', **kwargs)
        return report, self.path / 'output'

    def test_complete_august_and_descriptive_statistics(self):
        report, out = self.run_analysis(make_august_daily(), expected_cells=4, area_label='synthetic_test_mask')
        self.assertEqual(report['number_of_complete_months'], 1)
        self.assertEqual(report['number_of_complete_years'], 0)
        self.assertEqual(report['rejected_rows'], 0)
        daily = pd.read_csv(out / 'cleaned_daily_tmax.csv')
        stats = pd.read_csv(out / 'descriptive_statistics_tmax.csv')
        monthly = pd.read_csv(out / 'monthly_summary_tmax.csv')
        annual = pd.read_csv(out / 'annual_summary_tmax.csv')
        self.assertEqual(len(daily), 31)
        self.assertTrue(np.isnan(daily.loc[5, 'moving_average_7d_c']))
        self.assertAlmostEqual(daily.loc[6, 'moving_average_7d_c'], 22.4, places=10)
        self.assertAlmostEqual(daily.loc[30, 'moving_average_7d_c'], 24.8, places=10)
        row = stats.loc[stats['variable'] == 'weighted_mean_tmax_c'].iloc[0]
        self.assertAlmostEqual(row['mean'], 23.6, places=10)
        self.assertAlmostEqual(row['median'], 23.6, places=10)
        self.assertAlmostEqual(row['std'], statistics.stdev([22 + x * 0.1 for x in range(1,32)]), places=10)
        self.assertAlmostEqual(row['q95'], 24.95, places=10)
        self.assertTrue(bool(monthly.loc[0, 'time_complete']))
        self.assertAlmostEqual(monthly.loc[0, 'complete_month_mean_weighted_tmax_c'], 23.6)
        self.assertFalse(bool(annual.loc[0, 'time_complete']))
        self.assertTrue(np.isnan(annual.loc[0, 'complete_year_mean_weighted_tmax_c']))

    def test_bad_rows_are_quarantined_and_exact_duplicates_removed(self):
        base = make_august_daily()
        more = pd.concat([base, base.iloc[[0]]], ignore_index=True)
        invalid = base.iloc[[1, 2, 3, 4]].copy()
        invalid.loc[1, 'date'] = 'bad-date'
        invalid.loc[2, 'weighted_mean_tmax_c'] = 290  # Kelvin-like, never auto converted
        invalid.loc[3, 'maximum_tmax_c'] = -70  # Below weighted mean
        invalid.loc[4, 'valid_cells'] = -2
        df = pd.concat([more, invalid], ignore_index=True)
        report, out = self.run_analysis(df, expected_cells=4)
        self.assertEqual(report['original_rows'], 36)
        self.assertEqual(report['clean_rows'], 31)
        self.assertEqual(report['rejected_rows'], 4)
        self.assertEqual(report['exact_duplicate_keys_removed'], 1)
        reasons = ';'.join(pd.read_csv(out / 'rejected_rows.csv')['rejection_reason'].tolist())
        for name in ('invalid_date', 'out_of_range_weighted_mean_tmax_c', 'maximum_smaller_than_mean', 'invalid_valid_cells'):
            self.assertIn(name, reasons)

    def test_duplicate_conflict_is_an_error(self):
        df = make_august_daily()
        other = df.iloc[[0]].copy()
        other.loc[0, 'weighted_mean_tmax_c'] += 2
        with self.assertRaisesRegex(ValueError, 'Conflicting duplicate'):
            self.run_analysis(pd.concat([df, other], ignore_index=True))

    def test_missing_dates_do_not_get_interpolated(self):
        df = make_august_daily().drop(index=3)
        report, out = self.run_analysis(df)
        self.assertIn('2020-08-04', report['missing_dates_inside_span_by_region']['all_selected_cells'])
        daily = pd.read_csv(out / 'cleaned_daily_tmax.csv')
        self.assertTrue(np.isnan(daily.loc[daily['date'] == '2020-08-08', 'moving_average_7d_c'].iloc[0]))
        self.assertFalse(bool(pd.read_csv(out / 'monthly_summary_tmax.csv').loc[0, 'time_complete']))
        self.assertEqual(report['original_rows'], 30)

    def test_grid_weighting_distributions_and_sql_alias(self):
        grid = pd.DataFrame({
            'observation_date': ['2020-08-01', '2020-08-01', '2020-08-02', '2020-08-02'],
            'latitude': [0, 60, 0, 60],
            'longitude': [0, 10, 0, 10],
            'temperature_c': [10, 20, 12, 18],
            'statistic_type': ['daily_maximum'] * 4,
            'dataset_id': [2] * 4,
        })
        report, out = self.run_analysis(grid, expected_cells=2, area_label='synthetic_test_mask')
        self.assertEqual(report['input_type'], 'grid')
        daily = pd.read_csv(out / 'cleaned_daily_tmax.csv')
        self.assertAlmostEqual(daily.loc[0, 'weighted_mean_tmax_c'], (10 + 20*.5)/1.5, places=10)
        self.assertAlmostEqual(daily.loc[1, 'weighted_mean_tmax_c'], (12 + 18*.5)/1.5, places=10)
        dist = pd.read_csv(out / 'daily_gridcell_distribution_tmax.csv')
        self.assertAlmostEqual(dist.loc[0, 'grid_median_tmax_c'], 15, places=10)
        self.assertAlmostEqual(dist.loc[0, 'grid_q95_c'], 19.5, places=10)
        self.assertTrue((out / 'cleaned_gridcell_tmax.csv').exists())

    def test_grid_membership_change_is_detected(self):
        dates = pd.date_range('2020-08-01', periods=31)
        rows = []
        for d in dates:
            rows.append({'date': str(d.date()), 'latitude': 35, 'longitude': 5, 'tmax_c': 20})
            rows.append({'date': str(d.date()), 'latitude': 45 if d.day != 31 else 46,
                         'longitude': 5, 'tmax_c': 22})
        report, out = self.run_analysis(pd.DataFrame(rows), expected_cells=2)
        self.assertFalse(report['observed_grid_membership_consistent_by_region']['all_selected_cells'])
        monthly = pd.read_csv(out / 'monthly_summary_tmax.csv')
        self.assertFalse(bool(monthly.loc[0, 'grid_membership_consistent']))
        self.assertFalse(bool(monthly.loc[0, 'ready_for_period_analysis']))
        self.assertTrue(np.isnan(monthly.loc[0, 'complete_month_mean_weighted_tmax_c']))

    def test_multi_region_groups_not_pooled(self):
        df = pd.DataFrame({
            'date': ['2020-08-01']*2, 'region': ['north', 'south'],
            'valid_cells': [4, 4], 'weighted_mean_tmax_c': [5, 25],
            'maximum_tmax_c': [10, 30],
        })
        report, out = self.run_analysis(df)
        self.assertEqual(report['clean_rows'], 2)
        monthly = pd.read_csv(out / 'monthly_summary_tmax.csv')
        self.assertEqual(len(monthly), 2)
        self.assertEqual(set(monthly['mean_of_available_daily_weighted_tmax_c']), {5, 25})

    def test_spatial_incompleteness_is_flagged(self):
        df = make_august_daily()
        df.loc[2, 'valid_cells'] = 3
        report, out = self.run_analysis(df, expected_cells=4)
        monthly = pd.read_csv(out / 'monthly_summary_tmax.csv')
        self.assertTrue(bool(monthly.loc[0, 'time_complete']))
        self.assertFalse(bool(monthly.loc[0, 'spatial_complete']))
        self.assertTrue(np.isnan(monthly.loc[0, 'complete_month_mean_weighted_tmax_c']))

    def test_complete_leap_year(self):
        dates = pd.date_range('2020-01-01', '2020-12-31')
        df = pd.DataFrame({
            'date': dates.strftime('%Y-%m-%d'),
            'valid_cells': [2]*len(dates),
            'weighted_mean_tmax_c': [20.0]*len(dates),
            'maximum_tmax_c': [30.0]*len(dates),
        })
        report, out = self.run_analysis(df, expected_cells=2)
        self.assertEqual(report['number_of_complete_years'], 1)
        monthly = pd.read_csv(out / 'monthly_summary_tmax.csv')
        self.assertEqual(len(monthly), 12)
        annual = pd.read_csv(out / 'annual_summary_tmax.csv')
        self.assertEqual(annual.loc[0, 'expected_days'], 366)
        self.assertTrue(bool(annual.loc[0, 'time_complete']))
        self.assertAlmostEqual(annual.loc[0, 'complete_year_mean_weighted_tmax_c'], 20)

    def test_mixed_dataset_id_fails(self):
        df = make_august_daily()
        df['dataset_id'] = [1] + [2]*30
        with self.assertRaisesRegex(ValueError, 'Multiple dataset_id'):
            self.run_analysis(df)

    def test_filter_by_date_and_region(self):
        df = make_august_daily()
        df["region"] = ["north"] * len(df)
        other = df.copy()
        other["region"] = "south"
        other["weighted_mean_tmax_c"] += 5
        report, out = self.run_analysis(pd.concat([df, other], ignore_index=True),
                                        region_filter="south", start_date="2020-08-05", end_date="2020-08-10")
        self.assertEqual(report["clean_rows"], 6)
        self.assertEqual(report["rows_excluded_by_user_filters"], 56)
        self.assertEqual(set(pd.read_csv(out / "cleaned_daily_tmax.csv")["region"]), {"south"})

    def test_inconsistent_area_label_is_an_error(self):
        df = make_august_daily()
        df["study_area"] = "candidate_v2"
        with self.assertRaisesRegex(ValueError, "conflicts"):
            self.run_analysis(df, area_label="different_mask")

    def test_tmean_data_is_not_treated_as_tmax(self):
        df = make_august_daily()
        df['statistic_type'] = 'daily_mean'
        with self.assertRaisesRegex(ValueError, 'daily Tmax'):
            self.run_analysis(df)

    def test_invalid_coordinates_and_missing_temperature(self):
        grid = pd.DataFrame({
            'date': ['2020-08-01']*4,
            'latitude': [35, 91, 40, 45],
            'longitude': [0, 1, 2, 3],
            'tmax_c': [20, 21, None, 25],
        })
        report, out = self.run_analysis(grid)
        self.assertEqual(report['rejected_rows'], 2)
        self.assertEqual(report['clean_rows'], 2)

    def test_grid_reference_comparison_passes_and_fails(self):
        grid = pd.DataFrame({
            'date': ['2020-08-01']*2,
            'latitude': [0, 60], 'longitude': [0, 10], 'tmax_c': [10, 20],
        })
        reference = pd.DataFrame({
            'date': ['2020-08-01'], 'valid_cells': [2],
            'weighted_mean_tmax_c': [(10 + 20*.5)/1.5], 'maximum_tmax_c': [20],
        })
        ref_path = self.write(reference, 'reference.csv')
        report, out = self.run_analysis(grid, reference_daily=ref_path)
        self.assertTrue((out / 'reference_comparison.csv').exists())
        reference.loc[0, 'maximum_tmax_c'] = 24
        wrong_ref = self.write(reference, 'wrong_reference.csv')
        with self.assertRaisesRegex(ValueError, 'more than'):
            self.run_analysis(grid, reference_daily=wrong_ref)

    def test_committed_synthetic_fixture_statistics(self):
        # The fixture already in this branch, not the deleted PR #36 example.
        fixture = BASE / 'SYNTHETIC_august_2020_daily.csv'
        sample = pd.read_csv(fixture)
        self.assertEqual(len(sample), 31)
        numbers = sample['weighted_mean_tmax_c'].tolist()
        result = describe_values(numbers)
        self.assertAlmostEqual(result['mean'], statistics.mean(numbers), places=12)
        self.assertAlmostEqual(result['median'], statistics.median(numbers), places=12)
        self.assertAlmostEqual(result['std'], statistics.stdev(numbers), places=12)

    def test_real_pr35_august_daily_fixture(self):
        # Real 31-day August 2020 summary from PR #35.
        fixture = BASE / 'fixtures' / 'era5_tmax_daily_europe_2020_08.csv'
        self.assertTrue(fixture.exists())
        report = run_pipeline(fixture, self.path / 'real_results',
                              expected_cells=22904, area_label='candidate_v2')
        self.assertEqual(report['clean_rows'], 31)
        self.assertEqual(report['rejected_rows'], 0)
        self.assertEqual(report['number_of_complete_months'], 1)
        self.assertEqual(report['number_of_complete_years'], 0)
        cleaned = pd.read_csv(self.path / 'real_results' / 'cleaned_daily_tmax.csv')
        self.assertEqual(set(cleaned['valid_cells']), {22904})
        self.assertAlmostEqual(cleaned['weighted_mean_tmax_c'].mean(), 22.769, places=3)
        self.assertAlmostEqual(cleaned['maximum_tmax_c'].max(), 42.454, places=3)
        self.assertEqual(cleaned['date'].iloc[0], '2020-08-01')
        self.assertEqual(cleaned['date'].iloc[-1], '2020-08-31')


if __name__ == '__main__':
    unittest.main(verbosity=2)
