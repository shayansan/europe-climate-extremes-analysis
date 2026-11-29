# Statistical methods for extreme heat trends: learning examples

Related issues: #16, #17, #18, #19

> **Sample data only.** The values are synthetic, generated with an upward trend built in. They are not ERA5 results and say nothing about the real climate.
> The CSV on the `master` branch (`european_heat_summary_july_2020.csv`) has only two years per region (1940 and 2026), which is too few for a trend analysis.

## Files
- `statistical_methods_examples.xlsx`: worked examples with live Excel formulas
- `sample_heat_indicators.csv`: the sample data (1996-2025)

## Methods
**Hypothesis testing (#16).** State H0 (no trend) and H1 (a trend exists), choose alpha (0.05, two-sided) before testing, then reject H0 if p < alpha. Not rejecting H0 does not prove there is no trend.

**Mann-Kendall test (#17).** Compares every earlier value with every later one. S is the number of increases minus the number of decreases. Its variance is corrected for ties, then S is converted to Z (with continuity correction) and a two-sided p-value. It does not require normal data or a straight-line trend, but it assumes independent observations. Sen's slope (median of all pairwise slopes) gives the size of the change.

**Linear regression (#18).** Fits y = b0 + b1 × year by least squares. b1 × 10 is the change per decade. The assumptions (linearity, independence, constant variance, roughly normal residuals) are screened using residuals. Hot days are counts, so ordinary regression is only an approximation for them.

**Confidence intervals (#19).** estimate ± t critical × standard error. The workbook covers the slope, the means of two periods, their difference (Welch), and the difference between a confidence interval and a prediction interval.

**p-values and significance.** A p-value is the probability, assuming H0 and the test assumptions, of a result at least as extreme as the observed one. It is not the probability that H0 is true. Report the slope and its interval as well: statistical significance does not show that a change is practically important or what caused it.

## Results on the sample data
| Indicator | Mann-Kendall (S, p) | Sen slope per decade | Regression slope per decade (95% CI) |
|---|---|---|---|
| Summer mean Tmax (°C) | 240, < 0.001 | 0.52 | 0.54 (0.35 to 0.73) |
| Hot days | 155, 0.005 | 2.08 | 2.23 (1.01 to 3.45) |

## How to use
Start with the `MK_Small` sheet. Yellow cells are inputs. To use other data, replace the values on the `Data` sheet with exactly 30 consecutive years and no blanks (other lengths require changing the formula ranges). The sample-data wording and chart axis limits must be updated too.

## Limitations and next steps
- Repeat the analysis on processed multi-year indicators once available.
- If residuals or detrended values are autocorrelated, consider a modified Mann-Kendall test or an error model that allows for it.
