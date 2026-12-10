from pyspark.sql import SparkSession

spark = SparkSession.builder.getOrCreate()
bucket = "s3://air-health-bp-19757"

# 1. Read both sources and make them SQL tables
spark.read.json(bucket + "/raw/openaq/").createOrReplaceTempView("air_raw")
spark.read.csv(bucket + "/raw/admissions/", header=True, inferSchema=True).createOrReplaceTempView("adm_raw")

# 2. Clean air data: only valid values, no duplicate rows
air = spark.sql("""
    SELECT DISTINCT location_name, sensor_id, parameter, value,
           to_timestamp(datetime_utc) AS ts, to_date(datetime_utc) AS dt
    FROM air_raw
    WHERE value BETWEEN 0 AND 1000 AND datetime_utc IS NOT NULL
""")
bad = spark.sql("SELECT * FROM air_raw WHERE NOT (value BETWEEN 0 AND 1000) OR value IS NULL OR datetime_utc IS NULL")
air.createOrReplaceTempView("air")

# 3. Join: daily average per pollutant + admissions of the same day
result = spark.sql("""
    WITH daily AS (
        SELECT dt,
               avg(CASE WHEN parameter = 'pm25' THEN value END) AS pm25_avg,
               avg(CASE WHEN parameter = 'pm10' THEN value END) AS pm10_avg,
               avg(CASE WHEN parameter = 'no2'  THEN value END) AS no2_avg,
               avg(CASE WHEN parameter = 'o3'   THEN value END) AS o3_avg
        FROM air GROUP BY dt
    )
    SELECT to_date(a.date) AS dt, a.district, a.icd10_group, a.admissions,
           d.pm25_avg, d.pm10_avg, d.no2_avg, d.o3_avg
    FROM adm_raw a LEFT JOIN daily d ON d.dt = to_date(a.date)
    WHERE to_date(a.date) <= current_date() AND a.admissions >= 0
""")

# 4. Save as Parquet, one folder per day
air.write.mode("overwrite").partitionBy("dt").parquet(bucket + "/cleaned/air_hourly/")
bad.write.mode("overwrite").json(bucket + "/quarantine/air/")
result.write.mode("overwrite").partitionBy("dt").parquet(bucket + "/curated/air_health_daily/")

print(f"AIR rows ok={air.count()} quarantined={bad.count()}")
