#!/usr/bin/env python3
"""Merge GitHub traffic data into CSV files that keep the full history.

GitHub keeps traffic data for 14 days only. The Traffic workflow runs this
script every day, so the CSV files keep every day.

Usage: archive-traffic.py <api-dir> <data-dir> <date>

<api-dir> holds the API answers: views.json, clones.json, referrers.json, paths.json.
<data-dir> holds the CSV files. Missing files are created.
"""

import csv
import json
import sys
from pathlib import Path


def read_json(api_dir, name):
    with open(api_dir / name, encoding="utf-8") as f:
        return json.load(f)


def read_rows(path):
    if not path.exists():
        return []
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_rows(path, fields, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def merge_daily(path, entries):
    """Views and clones: one row per day. The API value replaces the saved value,
    because the newest answer is complete for days that were still running."""
    by_date = {row["date"]: row for row in read_rows(path)}
    for entry in entries:
        day = entry["timestamp"][:10]
        by_date[day] = {"date": day, "count": entry["count"], "uniques": entry["uniques"]}
    rows = [by_date[day] for day in sorted(by_date)]
    write_rows(path, ["date", "count", "uniques"], rows)


def merge_snapshot(path, fields, today, new_rows):
    """Referrers and paths: GitHub gives totals for the last 14 days only.
    Save one snapshot for each day; a second run on the same day replaces it."""
    rows = [row for row in read_rows(path) if row["date"] != today]
    rows.extend({"date": today, **row} for row in new_rows)
    write_rows(path, fields, rows)


def main():
    api_dir, data_dir, today = Path(sys.argv[1]), Path(sys.argv[2]), sys.argv[3]
    data_dir.mkdir(parents=True, exist_ok=True)

    merge_daily(data_dir / "views.csv", read_json(api_dir, "views.json")["views"])
    merge_daily(data_dir / "clones.csv", read_json(api_dir, "clones.json")["clones"])

    referrers = [
        {"referrer": r["referrer"], "count": r["count"], "uniques": r["uniques"]}
        for r in read_json(api_dir, "referrers.json")
    ]
    merge_snapshot(data_dir / "referrers.csv", ["date", "referrer", "count", "uniques"], today, referrers)

    paths = [
        {"path": p["path"], "title": p["title"], "count": p["count"], "uniques": p["uniques"]}
        for p in read_json(api_dir, "paths.json")
    ]
    merge_snapshot(data_dir / "paths.csv", ["date", "path", "title", "count", "uniques"], today, paths)


if __name__ == "__main__":
    main()
