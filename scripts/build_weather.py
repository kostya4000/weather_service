#!/usr/bin/env python3
"""Fetch weather for all Russian cities from Open-Meteo and build the static site.

The generated site in --out is a complete GitHub Pages artifact:
  index.html, app.js, style.css, favicon.svg
  api/v1/index.json
  api/v1/cities/index.json
  api/v1/weather/<city-id>.json
"""
import argparse
import json
import shutil
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_API_URL = "https://api.open-meteo.com/v1/forecast"
BASE_SITE_URL = "https://kostya4000.github.io/weather_service"
USER_AGENT = (
    "weather-service/1.0 (+https://github.com/kostya4000/weather_service)"
)

CURRENT_FIELDS = (
    "temperature_2m",
    "apparent_temperature",
    "relative_humidity_2m",
    "weather_code",
    "wind_speed_10m",
)
DAILY_FIELDS = (
    "weather_code",
    "temperature_2m_max",
    "temperature_2m_min",
    "precipitation_probability_max",
)

CONDITION_BY_CODE = {
    0: "clear",
    1: "mainly_clear",
    2: "partly_cloudy",
    3: "overcast",
    45: "fog",
    48: "fog",
    51: "drizzle",
    53: "drizzle",
    55: "drizzle",
    56: "freezing_drizzle",
    57: "freezing_drizzle",
    61: "rain",
    63: "rain",
    65: "rain",
    66: "freezing_rain",
    67: "freezing_rain",
    71: "snow",
    73: "snow",
    75: "snow",
    77: "snow_grains",
    80: "rain_showers",
    81: "rain_showers",
    82: "rain_showers",
    85: "snow_showers",
    86: "snow_showers",
    95: "thunderstorm",
    96: "thunderstorm_hail",
    99: "thunderstorm_hail",
}


def condition_from_code(code):
    if code is None:
        return "unknown"
    try:
        return CONDITION_BY_CODE.get(int(code), "unknown")
    except (TypeError, ValueError):
        return "unknown"


def load_cities(path: Path):
    cities = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(cities, list) or not cities:
        raise ValueError(f"No cities in {path}")
    ids = [c["id"] for c in cities]
    if len(ids) != len(set(ids)):
        raise ValueError("Duplicate city ids")
    return cities


def _retry_after_seconds(exc):
    value = exc.headers.get("Retry-After") if exc.headers else None
    if value:
        try:
            return max(1, int(float(value)))
        except ValueError:
            pass
    return 60


def fetch_batch(
    cities,
    api_url=DEFAULT_API_URL,
    timeout=60,
    retries=5,
    delay=0.0,
):
    params = {
        "latitude": ",".join(f"{c['latitude']:.4f}" for c in cities),
        "longitude": ",".join(f"{c['longitude']:.4f}" for c in cities),
        "current": ",".join(CURRENT_FIELDS),
        "daily": ",".join(DAILY_FIELDS),
        "timezone": "auto",
        "forecast_days": "2",
        "temperature_unit": "celsius",
        "wind_speed_unit": "ms",
    }
    url = f"{api_url}?{urllib.parse.urlencode(params)}"
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": USER_AGENT,
            "Accept": "application/json",
        },
    )

    last_error = None
    for attempt in range(1, retries + 1):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                payload = json.loads(response.read().decode("utf-8"))
            if isinstance(payload, dict) and len(cities) == 1:
                payload = [payload]
            if not isinstance(payload, list) or len(payload) != len(cities):
                got = len(payload) if isinstance(payload, list) else type(payload).__name__
                raise ValueError(
                    f"Expected {len(cities)} locations, got {got}"
                )
            for item in payload:
                if not isinstance(item, dict) or "current" not in item:
                    raise ValueError("Unexpected Open-Meteo response item")
            return payload
        except urllib.error.HTTPError as exc:
            last_error = exc
            if exc.code == 429:
                wait = _retry_after_seconds(exc) + 1
            else:
                wait = min(30, 2 ** attempt)
            if attempt < retries:
                print(
                    f"  Batch attempt {attempt}/{retries} failed: HTTP {exc.code}; "
                    f"retrying in {wait}s",
                    file=sys.stderr,
                    flush=True,
                )
                time.sleep(wait)
        except Exception as exc:  # noqa: BLE001 - retried below
            last_error = exc
            if attempt < retries:
                wait = min(30, 2 ** attempt)
                print(
                    f"  Batch attempt {attempt}/{retries} failed: {exc}; "
                    f"retrying in {wait}s",
                    file=sys.stderr,
                    flush=True,
                )
                time.sleep(wait)
    raise RuntimeError(f"Open-Meteo request failed after {retries} attempts: {last_error}")


def _at(values, index):
    if isinstance(values, list) and index < len(values):
        return values[index]
    return None


def _round(value, digits=1):
    if value is None:
        return None
    try:
        return round(float(value), digits)
    except (TypeError, ValueError):
        return None


def _int_or_none(value):
    if value is None:
        return None
    try:
        return int(round(float(value)))
    except (TypeError, ValueError):
        return None


def normalize_city_weather(city, raw, generated_at):
    current = raw.get("current") or {}
    daily = raw.get("daily") or {}
    dates = daily.get("time") if isinstance(daily.get("time"), list) else []

    current_code = _int_or_none(current.get("weather_code"))
    current_weather = {
        "time": current.get("time"),
        "temperature": _round(current.get("temperature_2m")),
        "feels_like": _round(current.get("apparent_temperature")),
        "humidity": _int_or_none(current.get("relative_humidity_2m")),
        "wind": _round(current.get("wind_speed_10m")),
        "weather_code": current_code,
        "condition": condition_from_code(current_code),
    }

    def day(index):
        if index >= len(dates):
            return None
        code = _int_or_none(_at(daily.get("weather_code"), index))
        return {
            "date": dates[index],
            "temperature_min": _round(_at(daily.get("temperature_2m_min"), index)),
            "temperature_max": _round(_at(daily.get("temperature_2m_max"), index)),
            "precipitation_probability": _int_or_none(
                _at(daily.get("precipitation_probability_max"), index)
            ),
            "weather_code": code,
            "condition": condition_from_code(code),
        }

    return {
        "id": city["id"],
        "city": city["name"],
        "region": city["region"],
        "federal_district": city["federal_district"],
        "latitude": city["latitude"],
        "longitude": city["longitude"],
        "timezone": raw.get("timezone"),
        "updated": generated_at,
        "current": current_weather,
        "today": day(0),
        "tomorrow": day(1),
    }


def write_json(path: Path, value, compact=True):
    path.parent.mkdir(parents=True, exist_ok=True)
    if compact:
        text = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    else:
        text = json.dumps(value, ensure_ascii=False, indent=2)
    path.write_text(text + "\n", encoding="utf-8")


def write_distribution(
    cities,
    weather_by_id,
    out_dir: Path,
    site_dir: Path,
    generated_at: str,
):
    out_dir = out_dir.resolve()
    if out_dir == Path("/") or out_dir == ROOT:
        raise ValueError(f"Refusing to clear output directory: {out_dir}")
    if out_dir.exists():
        shutil.rmtree(out_dir)
    out_dir.mkdir(parents=True)
    shutil.copytree(site_dir, out_dir, dirs_exist_ok=True)

    api_dir = out_dir / "api" / "v1"
    weather_dir = api_dir / "weather"
    weather_dir.mkdir(parents=True, exist_ok=True)

    city_index = [
        {
            "id": c["id"],
            "name": c["name"],
            "region": c["region"],
            "federal_district": c["federal_district"],
            "latitude": c["latitude"],
            "longitude": c["longitude"],
            "population": c["population"],
        }
        for c in cities
    ]
    write_json(api_dir / "cities" / "index.json", city_index)

    # Compact coordinate index for clients without TLS: a JSON array with one
    # "lat,lon,id" string per line, so an embedded device can stream it and
    # find the nearest city locally. (A .json extension is required for
    # githack to serve raw files over plain HTTP.)
    nearest = (
        "[\n"
        + ",\n".join(
            f'"{city["latitude"]:.6f},{city["longitude"]:.6f},{city["id"]}"'
            for city in cities
        )
        + "\n]\n"
    )
    (api_dir / "nearest.json").write_text(nearest, encoding="utf-8")

    for city in cities:
        weather = weather_by_id.get(city["id"])
        if weather is None:
            raise ValueError(f"Missing weather for {city['id']}")
        write_json(weather_dir / f"{city['id']}.json", weather)

    write_json(
        api_dir / "index.json",
        {
            "name": "Russian Cities Weather Service",
            "version": "1",
            "generated_at": generated_at,
            "source": "Open-Meteo",
            "source_url": "https://open-meteo.com/",
            "cities_count": len(cities),
            "base_url": BASE_SITE_URL,
            "endpoints": {
                "cities": "api/v1/cities/index.json",
                "weather": "api/v1/weather/{id}.json",
                "nearest": "api/v1/nearest.json",
            },
            "units": {
                "temperature": "°C",
                "wind": "m/s",
                "humidity": "%",
                "precipitation_probability": "%",
            },
            "update_interval_minutes": 30,
        },
        compact=False,
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--cities",
        default=str(ROOT / "data" / "cities.json"),
        help="Path to data/cities.json",
    )
    parser.add_argument(
        "--site",
        default=str(ROOT / "site"),
        help="Path to static site directory",
    )
    parser.add_argument(
        "--out",
        default=str(ROOT / "dist"),
        help="Output directory for GitHub Pages artifact",
    )
    parser.add_argument(
        "--api-url",
        default=DEFAULT_API_URL,
        help="Open-Meteo forecast endpoint",
    )
    # Open-Meteo free tier allows 600 locations per minute and rejects very
    # long GET URLs (HTTP 414), so batches of 300 are sent two at a time and
    # the next pair waits until the minute window resets.
    parser.add_argument("--batch-size", type=int, default=300)
    parser.add_argument(
        "--delay",
        type=float,
        default=65.0,
        help="Wait in seconds when the next batch would exceed the minute limit",
    )
    parser.add_argument("--locations-per-minute", type=int, default=600)
    parser.add_argument("--timeout", type=float, default=90.0)
    parser.add_argument("--retries", type=int, default=5)
    args = parser.parse_args()

    cities = load_cities(Path(args.cities))
    generated_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")

    weather_by_id = {}
    batches = [
        cities[i:i + args.batch_size]
        for i in range(0, len(cities), args.batch_size)
    ]
    print(f"Fetching weather for {len(cities)} cities in {len(batches)} batches...")
    locations_in_window = 0
    for index, batch in enumerate(batches, 1):
        if (
            args.locations_per_minute > 0
            and locations_in_window + len(batch) > args.locations_per_minute
            and locations_in_window > 0
        ):
            if args.delay > 0:
                print(
                    f"  Waiting {args.delay:.0f}s to respect Open-Meteo "
                    f"{args.locations_per_minute} locations/min limit...",
                    flush=True,
                )
                time.sleep(args.delay)
            locations_in_window = 0

        print(
            f"  Batch {index}/{len(batches)}: {len(batch)} cities",
            flush=True,
        )
        raw_items = fetch_batch(
            batch,
            api_url=args.api_url,
            timeout=args.timeout,
            retries=args.retries,
        )
        for city, raw in zip(batch, raw_items):
            weather_by_id[city["id"]] = normalize_city_weather(
                city, raw, generated_at
            )
        locations_in_window += len(batch)

    write_distribution(
        cities,
        weather_by_id,
        Path(args.out),
        Path(args.site),
        generated_at,
    )
    print(f"Built {len(weather_by_id)} weather files -> {Path(args.out).resolve()}")


if __name__ == "__main__":
    main()
