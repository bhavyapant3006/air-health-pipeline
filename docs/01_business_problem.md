# 1. Business problem

## Problem statement

Budapest's public-health office cannot tell in time whether high-pollution days are filling
emergency rooms, because air-quality data and hospital data sit in different places and are
merged by hand.

## As-is (today)

- An analyst downloads air-quality readings from a website and collects hospital Excel files by email.
- The two are merged manually in Excel once a month (about one working day each time).
- Results arrive 4–6 weeks after the bad-air days, so no early warning or advisory is possible.
- The process is error-prone: no validation, duplicates and missing days go unnoticed.

## To-be (with the pipeline)

- Air-quality data for all Budapest monitoring stations is collected **automatically every hour**
  from the OpenAQ API.
- Respiratory admissions per district are uploaded **daily** as a CSV.
- A nightly job cleans, validates, de-duplicates and joins both sources.
- By 06:00 every morning, yesterday's air quality and admissions can be queried with SQL and
  shown on a dashboard; days above the WHO PM2.5 guideline are flagged.

## scope of the project 
- This project covers the hourly ingestion of PM2.5, PM10, NO₂ and O₃ from all monitoring stations within 25 km of Budapest, 
together with daily respiratory admissions for the city's 23 districts in three diagnosis groups (synthetic data). 
- The pipeline cleans and validates the data, joins the two sources, calculates the KPIs with SQL queries, 
feeds a dashboard and sends email alerts when something fails.