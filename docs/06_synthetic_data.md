# 6. Synthetic data & GenAI prompt

Real hospital admissions are personal health data and cannot be shared for a course project,
so source 2 is synthetic. It was generated with a GenAI assistant (Claude, by Anthropic) on
9 December 2026.

## Prompt used

> Generate a synthetic CSV dataset of daily hospital admissions for respiratory illness in
> Budapest, Hungary, from 1 October 2026 to 31 December 2026. Columns: date (YYYY-MM-DD),
> district ("District 01" to "District 23"), icd10_group (asthma, copd, other_respiratory),
> admissions (integer). One row per date, district and group. Draw the counts from a Poisson
> distribution with base daily means of 2.2 (asthma), 1.6 (COPD) and 3.0 (other respiratory),
> multiplied by a random size factor between 0.6 and 1.5 for each district, a gradual increase
> of up to 25% towards winter, and 15% fewer admissions on weekends. Use random seed 42.
> Give me the Python code and the CSV file.

## Result

- File: `data/admissions_synthetic_budapest.csv`, 6,348 rows (92 days × 23 districts × 3 groups).
- Code: `code/generate_admissions.py`; running it reproduces exactly the same file.

## Assumptions and limitations

- The numbers are random and **not linked to air quality**. Correlation with PM2.5 is therefore
  expected to be close to zero; the dataset tests the pipeline, not a health hypothesis.
- Rows dated after the processing day are ignored by the Glue job, so the file also simulates
  future daily uploads.
- Only aggregated counts, no patient-level data, as the real system would require under GDPR.
