# 3. Pipeline architecture & costs

## Data sources
- The first source is the OpenAQ API, run by a non-profit that collects data from government air-quality monitoring stations. 
Data comes as JSON over a REST API, and every request sends a free API key in the X-API-Key header. 
Measurements are hourly, and the pipeline calls the API every hour. 
This gives about 4 pollutants × 24 hours per day for each station within 25 km of Budapest. 
The free key allows 60 requests per minute and 2,000 per hour, and OpenAQ must be credited when the data is used.
- The second source is daily hospital admissions for respiratory illness. 
In a real setting it would come from the Budapest hospital network; in this project it is synthetic (see doc 6). 
It arrives as a daily CSV file with the columns date, district, icd10_group, admissions. That is 23 districts × 3 diagnosis groups, or 69 rows per day. 
Because it is health data, it contains only aggregated counts and no patient IDs, in line with GDPR Article 9.
## Pipeline (data engineering lifecycle)

| Stage | AWS service | What happens | Why this service |
|-------|-------------|--------------|------------------|
| Ingestion | **AWS Lambda** + **Amazon EventBridge** (`rate(1 hour)`) | Lambda reads the API key from **Secrets Manager**, finds all PM2.5/PM10/NO₂/O₃ sensors near Budapest, downloads the last 3 hours of hourly values and writes one JSON Lines file to `s3://…/raw/openaq/` | Serverless, runs for ~1 minute per hour, no server to maintain |
| Ingestion | Manual / daily upload to **Amazon S3** | Admissions CSV goes to `raw/admissions/` | Simplest secure way to receive a hospital export |
| Storage | **Amazon S3** (SSE-KMS with **AWS KMS**) | Zones: `raw/` (unchanged), `cleaned/`, `curated/`, `quarantine/` | Cheap, durable data lake; raw data kept for reprocessing and audit |
| Transformation & integration | **AWS Glue** ETL job (Spark), nightly 02:00 UTC | Validates values, quarantines bad rows, removes duplicates, computes daily means per pollutant, **joins air quality with admissions by date**, writes Parquet partitioned by date | Managed Spark; scales without servers |
| Catalog | **AWS Glue crawler** + Data Catalog | Creates tables `air_hourly` and `air_health_daily` | Makes S3 data queryable by SQL |
| Serving | **Amazon Athena** | SQL analysis and KPI queries | Pay per query, no database to run |
| Serving | Dashboard (QuickSight in production; chart of Athena results in the lab) | Daily PM2.5 vs. admissions | Business users need a visual, not SQL |
| Monitoring | **CloudWatch** alarm, **EventBridge** rule, **SNS** | Email when Lambda errors or the Glue job fails | Failures are noticed the same day |

## Design decisions

- **Data lake, not data warehouse:** small volumes, cheap S3 storage, Athena charges only for queried data; no Redshift cluster to pay for.
- **Batch, not streaming:** the sources update hourly and daily, so a nightly join is enough. Kinesis would add cost without benefit.
- **Serverless, not cluster:** Lambda, Glue and Athena scale to zero; a one-person team has no servers to patch.
- **Parquet + date partitions:** columnar files and partitions reduce the data Athena scans, which lowers cost.
- **Region:** designed for eu-central-1 (Frankfurt, data stays in the EU); built in us-east-1 because the AWS Academy Learner Lab only allows us-east-1 and us-west-2.

## Monthly cost estimate (AWS Pricing Calculator, list prices)

| Service | Assumption | USD / month |
|---------|------------|------------:|
| AWS Lambda | 720 runs × 30 s × 256 MB | 0.09 |
| Amazon S3 | 2 GB Standard, ~5k PUT, ~100k GET | 0.12 |
| AWS Glue ETL | 30 runs × 2 DPU × 0.25 h × $0.44 | 6.60 |
| Amazon Athena | 0.1 TB scanned × $5 per TB | 0.50 |
| Amazon QuickSight | 1 author × $24 + 5 readers × $3 | 39.00 |
| Secrets Manager | 1 secret × $0.40 | 0.40 |
| AWS KMS | 1 key × $1 + ~20k requests | 1.06 |
| CloudWatch | 0.5 GB logs + 3 alarms | 0.62 |
| EventBridge, Glue Data Catalog, SNS | within free allowances | 0.00 |
| **Total** | | **48.39** |

About 80% of the cost is dashboard licences; the data pipeline itself costs about $9.39 per month.
The estimate was made with the AWS Pricing Calculator (us-east-1, December 2026 prices).

Sources: [Lambda pricing](https://aws.amazon.com/lambda/pricing/), [S3 pricing](https://aws.amazon.com/s3/pricing/),
[Glue pricing](https://aws.amazon.com/glue/pricing/), [Athena pricing](https://aws.amazon.com/athena/pricing/),
[QuickSight pricing](https://aws.amazon.com/quicksight/pricing/), [KMS pricing](https://aws.amazon.com/kms/pricing/),
[Secrets Manager pricing](https://aws.amazon.com/secrets-manager/pricing/), [CloudWatch pricing](https://aws.amazon.com/cloudwatch/pricing/).

## How the architecture supports the business goals

| Business goal | Supported by |
|---------------|--------------|
| Data ready by 06:00 every day | Hourly Lambda + nightly Glue schedule |
| No manual merging | Automated join in Glue |
| Trustworthy numbers | Validation, quarantine, de-duplication |
| Health data protected | KMS encryption, Secrets Manager, least-privilege IAM, aggregated data only |
| Affordable | Serverless, pay-per-use, ~$48/month |
