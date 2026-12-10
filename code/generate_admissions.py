"""Generates the synthetic admissions dataset (data/admissions_synthetic_budapest.csv).
Written by a GenAI assistant (Claude, Anthropic) from the prompt in docs/06_synthetic_data.md.
Run:  python generate_admissions.py
"""
import csv
import datetime as dt
import math
import random

random.seed(42)
START, END = dt.date(2026, 10, 1), dt.date(2026, 12, 31)
BASE = {"asthma": 2.2, "copd": 1.6, "other_respiratory": 3.0}   # average admissions per day
SIZE = {d: random.uniform(0.6, 1.5) for d in range(1, 24)}       # district size factor


def poisson(lam):
    limit, k, p = math.exp(-lam), 0, 1.0
    while True:
        p *= random.random()
        if p < limit:
            return k
        k += 1


with open("admissions_synthetic_budapest.csv", "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["date", "district", "icd10_group", "admissions"])
    day = START
    while day <= END:
        winter = 1 + 0.25 * ((day - START).days / 91)   # up to +25% towards winter
        weekend = 0.85 if day.weekday() >= 5 else 1.0    # 15% fewer at weekends
        for n in range(1, 24):
            for group, base in BASE.items():
                w.writerow([day.isoformat(), f"District {n:02d}", group,
                            poisson(base * SIZE[n] * winter * weekend)])
        day += dt.timedelta(days=1)
