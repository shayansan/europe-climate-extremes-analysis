"""Student 3: clean and summarize ERA5 daily maximum temperature CSVs.

Inputs supported:
1. Daily regional summary from PR #35 (one row per day).
2. Grid-cell observations from PR #35 / PR #38 (many rows per day).

Temperatures must ALREADY be in Celsius and grid cells must ALREADY be
selected using the team's agreed geographical mask. This script does not
invent missing data, infer European boundaries, or calculate heatwaves.
"""

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd


# Broad physical range: suspicious measurements are excluded and recorded,
# not silently converted from Kelvin or replaced with made-up temperatures.
MIN_TEMP_C = -100
MAX_TEMP_C = 70


def describe_values(values):
    """Basic descriptive statistics for a numerical column (sample std)."""
    s = pd.to_numeric(pd.Series(values), errors="coerce").dropna()
    if s.empty:
        return {key: np.nan for key in (
            "count", "mean", "median", "std", "min", "max", "q05",
            "q25", "q50", "q75", "q95", "iqr"
        )}
    return {
        "count": int(s.count()),
        "mean": float(s.mean()),
        "median": float(s.median()),
        "std": float(s.std(ddof=1)) if len(s) > 1 else np.nan,
        "min": float(s.min()),
        "max": float(s.max()),
        "q05": float(s.quantile(0.05)),
        "q25": float(s.quantile(0.25)),
        "q50": float(s.quantile(0.50)),
        "q75": float(s.quantile(0.75)),
        "q95": float(s.quantile(0.95)),
        "iqr": float(s.quantile(0.75) - s.quantile(0.25)),
    }


def prepare_input(filename, input_format):
    df = pd.read_csv(filename, low_memory=False)
    if df.empty:
        raise ValueError("The CSV contains no observations")

    if "observation_date" in df.columns and "date" not in df.columns:
        df = df.rename(columns={"observation_date": "date"})

    # The SQL exports may use 'temperature_c' rather than 'tmax_c'.
    if "temperature_c" in df.columns and "tmax_c" not in df.columns:
        df = df.rename(columns={"temperature_c": "tmax_c"})

    grid_columns = {"date", "latitude", "longitude", "tmax_c"}
    daily_columns = {"date", "valid_cells", "weighted_mean_tmax_c", "maximum_tmax_c"}

    if input_format == "auto":
        if grid_columns.issubset(df.columns):
            input_format = "grid"
        elif daily_columns.issubset(df.columns):
            input_format = "daily"
        else:
            raise ValueError("Unrecognized CSV columns; expected daily summary or grid observations")

    needed = grid_columns if input_format == "grid" else daily_columns
    if not needed.issubset(df.columns):
        raise ValueError(f"Missing required columns: {sorted(needed - set(df.columns))}")

    # Prevent silent pooling of datasets or different European masks.
    for field in ("dataset_id", "study_area", "mask_version"):
        if field in df.columns and df[field].dropna().nunique() > 1:
            raise ValueError(f"Multiple {field} values found. Process each separately.")
    if "statistic_type" in df.columns:
        statistic = df["statistic_type"].dropna().astype(str).str.lower().unique()
        if len(statistic) and not set(statistic).issubset({"daily_maximum", "tmax"}):
            raise ValueError("This script is for daily Tmax, not daily mean temperature")

    if "region" not in df.columns:
        df["region"] = "all_selected_cells"
    else:
        df["region"] = df["region"].astype("string").str.strip()
    return df, input_format


def clean_rows(original, input_format, expected_cells=None):
    """Keep valid observations, log rejected rows, remove exact duplicates."""
    df = original.copy()
    problems = pd.Series("", index=df.index, dtype="object")

    def flag(bad, message):
        mask = pd.Series(bad, index=df.index).fillna(True)
        problems.loc[mask] = problems.loc[mask] + message + ";"

    df["date"] = pd.to_datetime(df["date"], format="%Y-%m-%d", errors="coerce")
    flag(df["date"].isna(), "invalid_date")
    flag(df["region"].isna() | df["region"].eq(""), "missing_region")

    if input_format == "grid":
        numeric_cols = ["latitude", "longitude", "tmax_c"]
        keys = ["date", "region", "latitude", "longitude"]
        temp_cols = ["tmax_c"]
    else:
        numeric_cols = ["valid_cells", "weighted_mean_tmax_c", "maximum_tmax_c"]
        keys = ["date", "region"]
        temp_cols = ["weighted_mean_tmax_c", "maximum_tmax_c"]

    for col in numeric_cols:
        df[col] = pd.to_numeric(df[col], errors="coerce")
        flag(~np.isfinite(df[col]), "invalid_" + col)

    for col in temp_cols:
        flag(df[col].notna() & ~df[col].between(MIN_TEMP_C, MAX_TEMP_C),
             "out_of_range_" + col)

    if input_format == "grid":
        flag(df["latitude"].notna() & ~df["latitude"].between(-90, 90),
             "invalid_latitude")
        flag(df["longitude"].notna() & ~df["longitude"].between(-180, 180),
             "invalid_longitude")
        weights = np.cos(np.deg2rad(df["latitude"]))
        flag(df["latitude"].notna() & (weights < 1e-10), "unusable_area_weight")
    else:
        flag(df["valid_cells"].notna() & (
            (df["valid_cells"] <= 0) | (df["valid_cells"] % 1 != 0)),
            "invalid_valid_cells")
        flag(df["maximum_tmax_c"].notna() & df["weighted_mean_tmax_c"].notna()
             & (df["maximum_tmax_c"] < df["weighted_mean_tmax_c"] - 0.005),
             "maximum_smaller_than_mean")
        if expected_cells is not None:
            flag(df["valid_cells"].notna() & (df["valid_cells"] > expected_cells),
                 "exceeds_expected_cells")

    rejected = original.loc[problems.ne("")].copy()
    rejected["rejection_reason"] = problems.loc[problems.ne("")].values
    df = df.loc[problems.eq("")].copy()
    if df.empty:
        raise ValueError("Every row was rejected; check the CSV format and units")

    # Same key with different values is ambiguous: stop rather than choose one.
    duplicates = df.loc[df.duplicated(keys, keep=False)]
    if not duplicates.empty:
        differing = duplicates.groupby(keys, dropna=False)[temp_cols].nunique(dropna=False)
        if (differing > 1).any().any():
            raise ValueError("Conflicting duplicate observations found for the same date/location")
        if input_format == "daily":
            counts = duplicates.groupby(keys, dropna=False)["valid_cells"].nunique()
            if (counts > 1).any():
                raise ValueError("Conflicting valid_cells in duplicate daily summaries")

    before_dedup = len(df)
    df = df.drop_duplicates(keys).sort_values(keys).reset_index(drop=True)
    removed_duplicates = before_dedup - len(df)
    if input_format == "daily":
        df["valid_cells"] = df["valid_cells"].astype(int)
    return df, rejected, removed_duplicates


def make_daily_from_grid(grid):
    """Use cosine(latitude) weighting on already-selected ERA5 grid cells."""
    df = grid.copy()
    df["area_weight"] = np.cos(np.deg2rad(df["latitude"]))
    df["weighted_temp"] = df["tmax_c"] * df["area_weight"]
    groups = ["region", "date"]
    daily = df.groupby(groups, as_index=False).agg(
        valid_cells=("tmax_c", "size"),
        sum_weighted_temp=("weighted_temp", "sum"),
        sum_weights=("area_weight", "sum"),
        maximum_tmax_c=("tmax_c", "max"),
    )
    if (daily["sum_weights"] <= 0).any():
        raise ValueError("Invalid spatial weights")
    daily["weighted_mean_tmax_c"] = daily["sum_weighted_temp"] / daily["sum_weights"]
    daily = daily.drop(columns=["sum_weighted_temp", "sum_weights"])

    # Distribution over all cells each day (not the same as daily regional means).
    distribution = df.groupby(groups, as_index=False).agg(
        grid_mean_tmax_c=("tmax_c", "mean"),
        grid_median_tmax_c=("tmax_c", "median"),
        grid_std_tmax_c=("tmax_c", "std"),
        grid_min_tmax_c=("tmax_c", "min"),
        grid_max_tmax_c=("tmax_c", "max"),
    )
    for q in (0.05, 0.25, 0.75, 0.95):
        quantile = df.groupby(groups)["tmax_c"].quantile(q).rename(f"grid_q{int(q * 100):02d}_c").reset_index()
        distribution = distribution.merge(quantile, on=groups, validate="one_to_one")
    return daily, distribution


def add_daily_fields(daily, expected_cells=None):
    df = daily.copy().sort_values(["region", "date"]).reset_index(drop=True)
    df["year"] = df["date"].dt.year
    df["month"] = df["date"].dt.month
    if expected_cells is not None:
        df["spatial_coverage_fraction"] = df["valid_cells"] / expected_cells
        df["spatial_complete"] = df["valid_cells"].eq(expected_cells)
    else:
        df["spatial_coverage_fraction"] = np.nan
        df["spatial_complete"] = pd.NA  # Unknown, not falsely marked complete.

    df["moving_average_7d_c"] = np.nan
    for region, part in df.groupby("region"):
        # asfreq adds missing dates as NaN: rolling must not bridge gaps.
        values = part.set_index("date")["weighted_mean_tmax_c"].asfreq("D")
        rolling = values.rolling(7, min_periods=7).mean()
        df.loc[part.index, "moving_average_7d_c"] = part["date"].map(rolling)
    return df


def summarize_period(daily, period, expected_cells=None):
    keys = ["region", "year", "month"] if period == "month" else ["region", "year"]
    table = daily.groupby(keys, as_index=False).agg(
        days_present=("date", "nunique"),
        mean_of_available_daily_weighted_tmax_c=("weighted_mean_tmax_c", "mean"),
        median_of_available_daily_weighted_tmax_c=("weighted_mean_tmax_c", "median"),
        std_of_available_daily_weighted_tmax_c=("weighted_mean_tmax_c", "std"),
        max_gridcell_tmax_on_available_days_c=("maximum_tmax_c", "max"),
        mean_valid_cells=("valid_cells", "mean"),
        min_valid_cells=("valid_cells", "min"),
    )
    # Quantiles of DAILY regional weighted means within each period.
    for quantile_value in (0.05, 0.25, 0.75, 0.95):
        label = f"q{int(quantile_value * 100):02d}_available_daily_weighted_tmax_c"
        quantile = daily.groupby(keys)["weighted_mean_tmax_c"].quantile(quantile_value).rename(label).reset_index()
        table = table.merge(quantile, on=keys, validate="one_to_one")

    if period == "month":
        first = pd.to_datetime(dict(year=table["year"], month=table["month"], day=1))
        table["expected_days"] = first.dt.days_in_month
    else:
        leap = (table["year"] % 4 == 0) & ((table["year"] % 100 != 0) | (table["year"] % 400 == 0))
        table["expected_days"] = np.where(leap, 366, 365)
    table["time_coverage_fraction"] = table["days_present"] / table["expected_days"]
    table["time_complete"] = table["days_present"].eq(table["expected_days"])

    if expected_cells is not None:
        spatial = daily.groupby(keys)["spatial_complete"].all().reset_index(name="spatial_complete")
        table = table.merge(spatial, on=keys, validate="one_to_one")
        table["ready_for_period_analysis"] = table["time_complete"] & table["spatial_complete"]
    else:
        table["spatial_complete"] = pd.NA
        table["ready_for_period_analysis"] = pd.NA

    # Do NOT label partial August/July data as annual mean temperature.
    # A complete time series alone cannot confirm spatial completeness.
    complete = table["time_complete"] & (expected_cells is not None)
    if expected_cells is not None:
        complete = complete & table["spatial_complete"]
    table[f"complete_{period}_mean_weighted_tmax_c"] = (
        table["mean_of_available_daily_weighted_tmax_c"].where(complete)
    )
    return table


def descriptive_table(daily):
    results = []
    for region, part in daily.groupby("region"):
        for field in ("weighted_mean_tmax_c", "maximum_tmax_c", "valid_cells"):
            results.append({"region": region, "variable": field, **describe_values(part[field])})
    return pd.DataFrame(results)


def check_reference_daily(daily, reference_file, tolerance):
    """Optional check against the verified PR #35 daily CSV."""
    if daily["region"].nunique() != 1:
        raise ValueError("Reference daily comparison requires one region per file")
    other, kind = prepare_input(reference_file, "daily")
    other, rejected, dropped = clean_rows(other, "daily")
    if not rejected.empty:
        raise ValueError("Reference CSV contains invalid rows")
    paired = daily.merge(
        other[["date", "valid_cells", "weighted_mean_tmax_c", "maximum_tmax_c"]],
        on="date", suffixes=("_computed", "_reference"), how="outer", indicator=True,
        validate="one_to_one",
    )
    if not paired["_merge"].eq("both").all():
        raise ValueError("Reference CSV and grid CSV do not contain the same dates")
    paired["mean_difference_c"] = (paired["weighted_mean_tmax_c_computed"] - paired["weighted_mean_tmax_c_reference"]).abs()
    paired["max_difference_c"] = (paired["maximum_tmax_c_computed"] - paired["maximum_tmax_c_reference"]).abs()
    if (paired["valid_cells_computed"] != paired["valid_cells_reference"]).any():
        raise ValueError("Reference data has different valid grid-cell counts")
    if paired[["mean_difference_c", "max_difference_c"]].max().max() > tolerance:
        raise ValueError(f"Computed results differ from reference by more than {tolerance}°C")
    return paired.drop(columns="_merge")


def run_pipeline(input_path, output_dir, input_format="auto", area_label="unconfirmed_study_area",
                 expected_cells=None, reference_daily=None, tolerance=0.005,
                 start_date=None, end_date=None, region_filter=None):
    """Run the cleaning, descriptive statistics and period summaries."""
    if expected_cells is not None and expected_cells < 1:
        raise ValueError("Expected grid cell count must be positive")
    out = Path(output_dir)
    original, actual_format = prepare_input(input_path, input_format)
    cleaned, rejected, duplicate_count = clean_rows(original, actual_format, expected_cells)

    # If metadata includes a study area, do not overwrite it with an invented one.
    for key in ("study_area", "mask_version"):
        if key in original.columns and original[key].dropna().nunique() == 1:
            source_area = str(original[key].dropna().iloc[0])
            if area_label == "unconfirmed_study_area":
                area_label = source_area
            elif area_label != source_area:
                raise ValueError(f"Provided area label {area_label} conflicts with CSV {key} {source_area}")

    # Optional temporal and region filters; report how many rows were filtered.
    rows_before_filters = len(cleaned)
    if start_date is not None:
        cleaned = cleaned.loc[cleaned["date"] >= pd.Timestamp(start_date)].copy()
    if end_date is not None:
        cleaned = cleaned.loc[cleaned["date"] <= pd.Timestamp(end_date)].copy()
    if region_filter is not None:
        cleaned = cleaned.loc[cleaned["region"] == region_filter].copy()
    filtered_rows = rows_before_filters - len(cleaned)
    if cleaned.empty:
        raise ValueError("No valid observations remain after filtering")

    if actual_format == "grid":
        daily, distribution = make_daily_from_grid(cleaned)
    else:
        daily, distribution = cleaned, None

    daily = add_daily_fields(daily, expected_cells)
    # No interpolation of days. Capture missing dates WITHIN the observed span.
    missing_dates = {}
    for region, part in daily.groupby("region"):
        all_dates = pd.date_range(part["date"].min(), part["date"].max(), freq="D")
        absent = all_dates.difference(pd.DatetimeIndex(part["date"]))
        missing_dates[str(region)] = [str(d.date()) for d in absent]

    # Counts can match even when a different set of grid cells appears each
    # day. Check coordinates, not only the number of records.
    if actual_format == "grid":
        membership = cleaned.groupby(["region", "latitude", "longitude"])["date"].nunique()
        observed_days = cleaned.groupby("region")["date"].nunique()
        consistent_grid = {}
        for region, cell_day_count in membership.groupby(level="region"):
            consistent_grid[str(region)] = bool((cell_day_count == observed_days[region]).all())
    else:
        consistent_grid = None

    monthly = summarize_period(daily, "month", expected_cells)
    annual = summarize_period(daily, "year", expected_cells)
    if consistent_grid is not None:
        for table, period in ((monthly, "month"), (annual, "year")):
            table["grid_membership_consistent"] = table["region"].map(consistent_grid)
            if expected_cells is not None:
                table["ready_for_period_analysis"] = (
                    table["ready_for_period_analysis"] & table["grid_membership_consistent"]
                )
                table.loc[~table["grid_membership_consistent"],
                          f"complete_{period}_mean_weighted_tmax_c"] = np.nan
    stats = descriptive_table(daily)

    # Keep study-area identity with each output, especially for Student 5.
    for table in (daily, monthly, annual, stats):
        table["study_area_version"] = area_label
    if actual_format == "grid":
        cleaned["study_area_version"] = area_label
        distribution["study_area_version"] = area_label

    # Verify a reference file BEFORE writing outputs, to avoid saving an
    # apparently successful analysis after a failed cross-system check.
    comparison = None
    if reference_daily:
        comparison = check_reference_daily(daily, reference_daily, tolerance)

    out.mkdir(parents=True, exist_ok=True)
    daily.to_csv(out / "cleaned_daily_tmax.csv", index=False, date_format="%Y-%m-%d")
    monthly.to_csv(out / "monthly_summary_tmax.csv", index=False)
    annual.to_csv(out / "annual_summary_tmax.csv", index=False)
    stats.to_csv(out / "descriptive_statistics_tmax.csv", index=False)
    rejected.to_csv(out / "rejected_rows.csv", index=False)
    if actual_format == "grid":
        cleaned.to_csv(out / "cleaned_gridcell_tmax.csv", index=False, date_format="%Y-%m-%d")
        distribution.to_csv(out / "daily_gridcell_distribution_tmax.csv", index=False, date_format="%Y-%m-%d")
    if comparison is not None:
        comparison.to_csv(out / "reference_comparison.csv", index=False, date_format="%Y-%m-%d")

    report = {
        "input_file": str(input_path), "input_type": actual_format,
        "area_label_supplied_by_user": area_label,
        "variable": "ERA5 daily maximum 2-metre temperature (Tmax), Celsius",
        "original_rows": len(original), "clean_rows": len(cleaned),
        "rejected_rows": len(rejected), "exact_duplicate_keys_removed": duplicate_count,
        "rows_excluded_by_user_filters": filtered_rows,
        "user_filters": {"start_date": start_date, "end_date": end_date, "region": region_filter},
        "distinct_dates": int(daily["date"].nunique()),
        "first_date": str(daily["date"].min().date()),
        "last_date": str(daily["date"].max().date()),
        "missing_dates_inside_span_by_region": missing_dates,
        "source_dataset_id": (str(original["dataset_id"].dropna().iloc[0])
                              if "dataset_id" in original and original["dataset_id"].notna().any() else None),
        "expected_cells_per_day": expected_cells,
        "observed_grid_membership_consistent_by_region": consistent_grid,
        "original_missing_values_by_column": original.isna().sum().astype(int).to_dict(),
        "rejection_reason_counts": {
            name: int(rejected["rejection_reason"].fillna("").str.contains(name, regex=False).sum())
            for name in sorted({part for reasons in rejected["rejection_reason"].fillna("")
                                for part in reasons.split(";") if part})
        },
        "number_of_complete_months": int(monthly["time_complete"].sum()),
        "number_of_complete_years": int(annual["time_complete"].sum()),
        "number_of_ready_months": int(monthly["ready_for_period_analysis"].fillna(False).sum()),
        "number_of_ready_years": int(annual["ready_for_period_analysis"].fillna(False).sum()),
        "method": "latitude cosine area weighting for grid input; no reweighting for already weighted daily summaries",
        "warnings": [
            "Study-area identity is user supplied; this script does not apply or validate a Europe land mask.",
            "Quarantined invalid rows are not interpolated or silently repaired.",
            "Physical plausibility range [-100, 70]°C is a screening bound, not an extreme-event threshold.",
            "Completeness of the European mask cannot be verified from an exported CSV alone.",
            "One-month results do not establish an annual or long-term trend.",
            "Grid-level quantiles and regional-mean daily quantiles describe different distributions.",
            "This script does not calculate percentile-based heatwave indicators.",
        ],
    }
    if consistent_grid is not None and not all(consistent_grid.values()):
        report["warnings"].append("Grid-cell membership changes between dates in one or more regions.")
    with open(out / "quality_report.json", "w", encoding="utf-8") as file:
        json.dump(report, file, indent=2)
    print(f"Input: {input_path} ({actual_format})")
    print(f"Rows: {len(original)} read, {len(cleaned)} kept, {len(rejected)} rejected, {duplicate_count} duplicate keys removed")
    print(f"Daily summaries: {len(daily)}; complete months: {report['number_of_complete_months']}; full years: {report['number_of_complete_years']}")
    print(f"Files saved in: {out}")
    return report


def main():
    parser = argparse.ArgumentParser(description="Student 3 ERA5 Tmax data cleaning and descriptive statistics")
    parser.add_argument("--input", required=True, help="CSV exported by Student 1")
    parser.add_argument("--output-dir", default="data/processed/student3_analysis")
    parser.add_argument("--format", choices=["auto", "daily", "grid"], default="auto")
    parser.add_argument("--area-label", default="unconfirmed_study_area")
    parser.add_argument("--expected-cells", type=int, default=None,
                        help="Number of expected selected grid cells (e.g. 22904 for August candidate_v2)")
    parser.add_argument("--reference-daily", default=None, help="Optional existing daily CSV to verify grid aggregations")
    parser.add_argument("--tolerance", type=float, default=0.005)
    parser.add_argument("--start-date", default=None, help="Filter from this date, YYYY-MM-DD")
    parser.add_argument("--end-date", default=None, help="Filter through this date, YYYY-MM-DD")
    parser.add_argument("--region", default=None, help="Optional existing region label to keep")
    args = parser.parse_args()
    run_pipeline(args.input, args.output_dir, args.format, args.area_label,
                 args.expected_cells, args.reference_daily, args.tolerance,
                 args.start_date, args.end_date, args.region)


if __name__ == "__main__":
    main()
