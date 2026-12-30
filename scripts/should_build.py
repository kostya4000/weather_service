#!/usr/bin/env python3
"""Emit build=true/false for GitHub Actions based on published data age."""
import datetime as dt
import json
import os
import sys
import time
import urllib.request

META_URL = os.environ.get(
    "WEATHER_META_URL",
    "https://kostya4000.github.io/weather_service/api/v1/index.json",
)
MIN_AGE_MINUTES = float(os.environ.get("MIN_AGE_MINUTES", "25"))


def main():
    age_minutes = None
    try:
        url = f"{META_URL}?t={int(time.time())}"
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "weather-service-freshness-check",
                "Cache-Control": "no-cache",
            },
        )
        with urllib.request.urlopen(req, timeout=20) as response:
            meta = json.loads(response.read().decode("utf-8"))
        generated_at = meta.get("generated_at")
        if generated_at:
            published = dt.datetime.fromisoformat(
                generated_at.replace("Z", "+00:00")
            )
            now = dt.datetime.now(dt.timezone.utc)
            age_minutes = (now - published).total_seconds() / 60.0
    except Exception as exc:  # noqa: BLE001 - build on any check failure
        print(f"Freshness check failed: {exc}", file=sys.stderr)

    if age_minutes is None:
        print("Weather age unknown, rebuilding", file=sys.stderr)
        build = True
    else:
        print(
            f"Published weather age: {age_minutes:.1f} min "
            f"(threshold {MIN_AGE_MINUTES:.0f} min)",
            file=sys.stderr,
        )
        build = age_minutes >= MIN_AGE_MINUTES

    print(f"build={'true' if build else 'false'}")


if __name__ == "__main__":
    main()
