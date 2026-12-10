import json, os, time, urllib.request
from datetime import datetime, timedelta, timezone
import boto3

API = "https://api.openaq.org/v3"


def lambda_handler(event, context):
    # 1. read the OpenAQ API key from Secrets Manager
    secret = boto3.client("secretsmanager").get_secret_value(SecretId="openaq/api-key")
    key = json.loads(secret["SecretString"])["api_key"]

    def get(path):
        time.sleep(1.1)  # OpenAQ allows max 60 calls per minute
        request = urllib.request.Request(API + path, headers={"X-API-Key": key})
        return json.loads(urllib.request.urlopen(request).read())["results"]

    # 2. time window: last 3 hours (plus extra days for a backfill)
    end = datetime.now(timezone.utc)
    start = end - timedelta(hours=3, days=event.get("days_back", 0))
    window = f"&datetime_from={start:%Y-%m-%dT%H:%M:%SZ}&datetime_to={end:%Y-%m-%dT%H:%M:%SZ}"

    # 3. all stations within 25 km of Budapest, then hourly values per sensor
    rows = []
    for station in get("/locations?coordinates=47.4979,19.0402&radius=25000&limit=100"):
        for sensor in station["sensors"]:
            param = sensor["parameter"]["name"]
            if param in ("pm25", "pm10", "no2", "o3"):
                for m in get(f"/sensors/{sensor['id']}/hours?limit=1000" + window):
                    rows.append({"location_name": station["name"], "sensor_id": sensor["id"],
                                 "parameter": param, "value": m["value"],
                                 "datetime_utc": m["period"]["datetimeFrom"]["utc"]})

    # 4. save as one file in the raw zone of S3
    file = f"raw/openaq/openaq_{end:%Y%m%d_%H%M}.json"
    boto3.client("s3").put_object(Bucket=os.environ["BUCKET"], Key=file,
                                  Body="\n".join(json.dumps(r) for r in rows))
    print(f"Saved {len(rows)} rows to {file}")
    return {"rows": len(rows)}
