-- Air & Health pipeline: Athena queries (database: air_health)

-- Q1: how much data do we have?
SELECT COUNT(*) AS rows, MIN(dt) AS first_day, MAX(dt) AS last_day
FROM air_health_daily;

-- Q2: daily air quality vs. admissions (dashboard data)
SELECT dt, ROUND(pm25_avg, 1) AS pm25, ROUND(no2_avg, 1) AS no2,
       SUM(admissions) AS admissions
FROM air_health_daily
WHERE pm25_avg IS NOT NULL
GROUP BY dt, pm25_avg, no2_avg
ORDER BY dt;

-- Q3: bad-air days (PM2.5 above the WHO 24-hour guideline of 15 µg/m³)
SELECT dt, ROUND(pm25_avg, 1) AS pm25, SUM(admissions) AS admissions
FROM air_health_daily
WHERE pm25_avg > 15
GROUP BY dt, pm25_avg
ORDER BY pm25 DESC;

-- Q4 (KPI freshness): hours since the newest reading
SELECT MAX(ts) AS newest_hour,
       date_diff('hour', MAX(ts), CAST(now() AS timestamp)) AS hours_old
FROM air_hourly;

-- Q5 (KPI coverage): % of the last 30 days that have air data
SELECT ROUND(100.0 * COUNT_IF(pm25_avg IS NOT NULL) / COUNT(*), 1) AS coverage_pct
FROM air_health_daily
WHERE CAST(dt AS date) >= current_date - INTERVAL '30' DAY;

-- Dashboard view: always shows the newest data after the nightly run
CREATE OR REPLACE VIEW dashboard AS
SELECT dt, ROUND(pm25_avg, 1) AS pm25, ROUND(no2_avg, 1) AS no2,
       SUM(admissions) AS admissions
FROM air_health_daily
WHERE pm25_avg IS NOT NULL
GROUP BY dt, pm25_avg, no2_avg;
