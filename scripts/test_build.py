#!/usr/bin/env python3
"""Offline end-to-end test of the weather builder using a local mock API."""
import json
import subprocess
import sys
import tempfile
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build_weather as bw  # noqa: E402


class MockHandler(BaseHTTPRequestHandler):
    requests = 0
    locations = 0

    def log_message(self, *args):
        pass

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        query = urllib.parse.parse_qs(parsed.query)
        lats = query.get("latitude", [""])[0].split(",")
        lons = query.get("longitude", [""])[0].split(",")
        assert len(lats) == len(lons) and lats != [""]
        assert query.get("timezone") == ["auto"]
        assert query.get("forecast_days") == ["2"]
        assert query.get("wind_speed_unit") == ["ms"]
        assert "temperature_2m" in query.get("current", [""])[0]
        assert "precipitation_probability_max" in query.get("daily", [""])[0]
        MockHandler.requests += 1
        MockHandler.locations += len(lats)

        items = []
        for idx, (lat, lon) in enumerate(zip(lats, lons)):
            base = float(lat) + idx * 0.01
            items.append({
                "latitude": float(lat),
                "longitude": float(lon),
                "timezone": "Europe/Moscow",
                "utc_offset_seconds": 10800,
                "current": {
                    "time": "2026-12-29T20:45",
                    "temperature_2m": round(base - 60, 2),
                    "apparent_temperature": round(base - 65, 2),
                    "relative_humidity_2m": 81.4,
                    "weather_code": 3,
                    "wind_speed_10m": 4.26,
                },
                "daily": {
                    "time": ["2026-12-29", "2026-12-30"],
                    "weather_code": [3, 71],
                    "temperature_2m_max": [-1.24, -2.04],
                    "temperature_2m_min": [-6.16, -8.05],
                    "precipitation_probability_max": [35.2, 60.7],
                },
            })
        body = json.dumps(items).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main():
    server = ThreadingHTTPServer(("127.0.0.1", 0), MockHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "dist"
            cmd = [
                sys.executable,
                str(ROOT / "scripts" / "build_weather.py"),
                "--cities", str(ROOT / "data" / "cities.json"),
                "--site", str(ROOT / "site"),
                "--out", str(out),
                "--api-url", f"http://127.0.0.1:{port}/v1/forecast",
                "--batch-size", "250",
                "--delay", "0",
            ]
            proc = subprocess.run(cmd, text=True, capture_output=True)
            if proc.returncode != 0:
                print(proc.stdout)
                print(proc.stderr, file=sys.stderr)
                raise SystemExit(proc.returncode)
            print(proc.stdout.strip())

            cities = bw.load_cities(ROOT / "data" / "cities.json")
            assert MockHandler.requests == (len(cities) + 249) // 250, (
                MockHandler.requests
            )
            assert MockHandler.locations == len(cities)

            for name in ("index.html", "app.js", "style.css", "favicon.svg"):
                assert (out / name).is_file(), name

            meta = json.loads((out / "api/v1/index.json").read_text())
            assert meta["cities_count"] == len(cities)
            index = json.loads((out / "api/v1/cities/index.json").read_text())
            assert len(index) == len(cities)
            assert len({c["id"] for c in index}) == len(cities)
            nearest = json.loads((out / "api/v1/nearest.json").read_text())
            assert len(nearest) == len(cities)
            assert nearest[0].count(",") == 2

            for city_id in ("moskva", "sankt-peterburg", "kirov"):
                city = next(c for c in cities if c["id"] == city_id)
                w = json.loads((out / "api/v1/weather" / f"{city_id}.json").read_text())
                assert w["id"] == city_id
                assert w["city"] == city["name"]
                assert w["timezone"] == "Europe/Moscow"
                assert w["current"]["weather_code"] == 3
                assert w["current"]["condition"] == "overcast"
                assert w["current"]["humidity"] == 81
                assert w["current"]["wind"] == 4.3
                assert w["today"]["weather_code"] == 3
                assert w["today"]["condition"] == "overcast"
                assert w["today"]["precipitation_probability"] == 35
                assert w["tomorrow"]["weather_code"] == 71
                assert w["tomorrow"]["condition"] == "snow"
                assert w["tomorrow"]["precipitation_probability"] == 61
                assert w["today"]["temperature_min"] == -6.2
                assert w["today"]["temperature_max"] == -1.2

            # Count generated files: cities index + weather + metadata
            weather_files = list((out / "api/v1/weather").glob("*.json"))
            assert len(weather_files) == len(cities)
        print(
            f"OK: {len(cities)} cities, {MockHandler.requests} mock API requests, "
            f"{len(cities)} weather files"
        )
    finally:
        server.shutdown()


if __name__ == "__main__":
    main()
