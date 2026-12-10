# Air & Health Early Warning — Budapest

A serverless AWS data pipeline that joins **hourly air-quality data** from the external
[OpenAQ API](https://docs.openaq.org/) with **daily hospital respiratory admissions**
(synthetic CSV uploaded to S3), so Budapest's public-health office can see pollution-linked
admission spikes the next morning instead of weeks later.

Author: Bhavya Pant (FRB2G1) · Built in the AWS Academy Learner Lab (region us-east-1)

## Architecture at a glance

```
OpenAQ API ──(Lambda, scheduled by EventBridge)──► S3 raw/openaq/ ─┐
Admissions CSV ──(upload)────────────────────────► S3 raw/admissions/ ─┤
                                                                     ▼
                         AWS Glue ETL job (clean, validate, de-duplicate, join)
                                                                     ▼
                     S3 cleaned/ + curated/ (Parquet, partitioned by date)
                                                                     ▼
                     Glue crawler → Data Catalog → Amazon Athena (SQL, KPIs) → dashboard
Security & operations: IAM (LabRole), KMS, Secrets Manager, CloudWatch alarm, EventBridge rule, SNS email
```

## Documentation

| # | File | Content |
|---|------|---------|
| 1 | [Business problem](docs/01_business_problem.md) | Use case, as-is vs to-be |
| 2 | [Stakeholders & value](docs/02_stakeholders_value.md) | Target audience and business benefits |
| 3 | [Architecture & costs](docs/03_architecture_costs.md) | Pipeline design, service choices, monthly cost |
| 4 | [KPIs](docs/04_kpis.md) | Five KPIs, targets, references, how they are measured |
| 5 | [Implementation & results](docs/05_implementation.md) | Step-by-step execution, code, results, proof of repeated runs |
| 6 | [Synthetic data & GenAI prompt](docs/06_synthetic_data.md) | How the admissions data was generated |

## Repository contents

| Folder | Content |
|--------|---------|
| `code/lambda_function.py` | Ingestion: calls OpenAQ, writes JSON Lines to `raw/openaq/` |
| `code/glue_job.py` | Transformation: cleaning, de-duplication, join, Parquet output |
| `code/generate_admissions.py` | Script that generates the synthetic admissions data |
| `sql/athena_queries.sql` | Analysis and KPI queries |
| `data/admissions_synthetic_budapest.csv` | The synthetic dataset (source 2) |
| `images/` | Screenshots from the AWS console |
