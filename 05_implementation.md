# 5. Implementation & results

Built in the AWS Academy Learner Lab, region us-east-1, on 9–10 December 2026.
All services use the lab's pre-created IAM role `LabRole` (the lab does not allow creating roles).

## 5.1 Setup

1. **KMS key** `air-health-key` created for encryption.
2. **S3 bucket** `air-health-bp-19757` with default encryption SSE-KMS and the zones
   `raw/admissions/`, `raw/openaq/`, `cleaned/`, `curated/`, `quarantine/`, `athena-results/`.
3. **Admissions CSV** uploaded to `raw/admissions/`.
4. **Secrets Manager** secret `openaq/api-key` holds the OpenAQ API key, so it is never in the code.


## 5.2 Ingestion — Lambda (`code/lambda_function.py`)

- Runs **every hour**, triggered by the EventBridge rule `air-health-hourly` (`rate(1 hour)`).
- Step 1: one API call to `/v3/locations` finds all stations within 25 km of Budapest's centre.
- Step 2: one call per PM2.5 / PM10 / NO₂ / O₃ sensor to `/v3/sensors/{id}/hours` gets the hourly
  values of the last 3 hours. The overlap means a missed run is filled by the next one; duplicates
  are removed later in Glue.
- It waits 1.1 s between calls to stay under OpenAQ's limit of 60 requests per minute.
- Output: one JSON Lines file per run, e.g. `raw/openaq/openaq_20261209_1400.json`.
- A one-time backfill (`{"days_back": 30}`) loaded the last 30 days.

**API call frequency:** about 100 calls per run (1 location call + 1 per sensor), 24 runs per day
= about 2,400 calls per day (~100 per hour), well below the 2,000 per hour limit.
A normal run takes about 110 s and 95 MB of memory; the 30-day backfill loaded 32,112 rows in 132 s.



## 5.3 Transformation & integration — Glue (`code/glue_job.py`)

The job `air-health-nightly-etl` (Spark, 2 × G.1X workers) runs nightly at 02:00 UTC
(schedule `nightly-0200`):

| Step | What it does | Data cleaning purpose |
|------|--------------|-----------------------|
| 1 | Reads all files in `raw/openaq/` and `raw/admissions/` as SQL tables | Both sources in one place |
| 2 | Spark SQL `WHERE value BETWEEN 0 AND 1000 AND datetime_utc IS NOT NULL`, converts text to timestamp/date | Removes impossible or missing values, correct data types |
| 3 | Writes the rejected rows to `quarantine/air/` | Bad data is kept for checking, not silently lost |
| 4 | `SELECT DISTINCT` | Removes duplicates from overlapping hourly runs |
| 5 | Reads admissions, keeps rows up to today with admissions ≥ 0 | Removes future dates and invalid counts |
| 6 | Daily mean per pollutant (`avg(CASE WHEN parameter = …)`) | Aggregation to the same grain as admissions |
| 7 | **SQL LEFT JOIN of admissions with daily air quality on the date** | Integration of the two sources |
| 8 | Writes Parquet, partitioned by date, to `cleaned/air_hourly/` and `curated/air_health_daily/` | Faster, cheaper queries |

The Glue crawler `air-health-crawler` (nightly 02:30 UTC) creates the tables
`air_hourly` and `air_health_daily` in the database `air_health`.
The first run took 1 min 32 s on 2 DPU (G.1X).



## 5.4 Serving — Athena (`sql/athena_queries.sql`)

| Query | Result | Interpretation |
|-------|--------|----------------|
| Q1 rows and date range | 4,830 rows, 2026-10-01 to 2026-12-09 | Admissions up to today (70 days × 23 districts × 3 groups); future rows are filtered out |
| Q2 daily air vs. admissions | 31 days with air data (9 Nov – 9 Dec, from the 30-day backfill plus hourly runs) | Used for the dashboard chart |
| Q3 bad-air days (PM2.5 > 15 µg/m³) | 23 of 31 days | Peaks on 9 Nov (46.6) and 1–4 Dec (40–47 µg/m³); on these days the health office would issue an advisory |
| Q4 freshness | newest hour 2026-12-09 20:00 UTC, 3 h old | KPI met (≤ 26 h) |
| Q5 coverage | 100% | KPI met (≥ 95%) |

**Dashboard:** QuickSight is not available in the Learner Lab, so the Athena view `dashboard` was
created. It always holds the newest data after the nightly run. Its result was exported to Excel as a
combo chart (admissions as bars, PM2.5 as a line). In production, QuickSight would read the same view
with a daily SPICE refresh at 03:00.



## 5.5 Proof that the pipeline runs repeatedly

The pipeline is scheduled, not run by hand:

- EventBridge rule `air-health-hourly`, `rate(1 hour)`, status Enabled.
- Automatic Lambda runs every hour since the trigger was added (about 22:30 UTC on 9 Dec): 3 of 3 successful, 0 errors (CloudWatch).
- Glue job schedule `nightly-0200` is activated; the job ran successfully 2 times, followed by 2 crawler runs.
- After the second Glue run, the freshness query showed data 3 hours old.


## 5.6 Monitoring

- SNS topic `air-health-alerts` with a confirmed email subscription.
- CloudWatch alarm `air-health-ingest-errors`: Lambda errors ≥ 1 in 1 hour (state OK).
- EventBridge rule `air-health-glue-failed`: Glue job state FAILED or TIMEOUT (Enabled).



## 5.7 Limitations and next steps

- Admissions are synthetic, so the analysis shows that the pipeline works, not a medical finding.
- Every district uses the city-wide daily mean; next step: map districts to the nearest station.
- QuickSight is not available in the learner lab; the dashboard was made from Athena results.
