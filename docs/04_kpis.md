# 4. KPIs

The project is accepted when the five KPIs below are met. Each target has a basis (reference)
and is measured inside the pipeline.

| # | Category | KPI | Target | Basis / reference | How it is measured in the pipeline |
|---|----------|-----|--------|-------------------|-------------------------------------|
| 1 | Freshness | Age of the newest air-quality hour in the cleaned data | ≤ 26 hours, so yesterday is complete by 06:00 on ≥ 95% of days | Glue runs at 02:00 UTC (~5 min) + buffer; OpenAQ publishes hourly averages | Athena: `date_diff('hour', MAX(ts), now())` on `air_hourly` (see `sql/athena_queries.sql`) |
| 2 | Reliability | Successful hourly ingestion runs | ≥ 99% per month (≤ 7 failures of 720) | [AWS Lambda SLA](https://aws.amazon.com/lambda/sla/) is 99.95%; the rest covers API outages and [OpenAQ rate limits](https://docs.openaq.org/using-the-api/rate-limits) (60/min, 2,000/h) | CloudWatch metrics of `air-health-ingest`: (Invocations − Errors) ÷ Invocations; alarm emails on any error |
| 3 | Correctness | Share of invalid air-quality rows | < 1% quarantined | Measured error rate of the OpenAQ data in the first run, plus buffer; values must be 0–1000 µg/m³ | Glue log line `AIR rows ok=… quarantined=…`; bad rows are written to `quarantine/air/` |
| 4 | Coverage | District-days in the last 30 days that have air-quality data | ≥ 95% | Allows about 1.5 missing days per month | Athena: share of `pm25_avg IS NOT NULL` (query Q5) in `air_health_daily` |
| 5 | Cost | Monthly AWS cost | ≤ $56 | AWS Pricing Calculator estimate $48.39 + 15% buffer ([doc 3](03_architecture_costs.md)) | AWS Budgets / Cost Explorer (in the lab: budget used on the Learner Lab page) |

Business-value indicator (reported, no target): number of days with PM2.5 above the
[WHO 2021 air quality guideline](https://www.who.int/publications/i/item/9789240034228) of
15 µg/m³ (24-hour mean), with the admissions on those days (Athena query Q3).

## Measured results

| KPI | Target | Measured | Met? |
|-----|--------|----------|------|
| Freshness | ≤ 26 h | 3 h (newest hour 2026-12-09 20:00 UTC) | ✅ |
| Reliability | ≥ 99% | [FILL] of [FILL] runs successful | [FILL] |
| Correctness | < 1% | [FILL] quarantined of [FILL] rows | [FILL] |
| Coverage | ≥ 95% | 100% | ✅ |
| Cost | ≤ $56/month | $[FILL] of lab budget used | [FILL] |

Business-value indicator: PM2.5 was above 15 µg/m³ on **23 of 31 days** (query Q3).
