#!/usr/bin/env python3
"""Prepare data/cities.json from the hflabs/city dataset (all Russian cities)."""
import csv
import json
import re
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data" / "cities_ru.csv"
DST = ROOT / "data" / "cities.json"

TRANSLIT = {
    "а": "a", "б": "b", "в": "v", "г": "g", "д": "d", "е": "e", "ё": "e",
    "ж": "zh", "з": "z", "и": "i", "й": "y", "к": "k", "л": "l", "м": "m",
    "н": "n", "о": "o", "п": "p", "р": "r", "с": "s", "т": "t", "у": "u",
    "ф": "f", "х": "kh", "ц": "ts", "ч": "ch", "ш": "sh", "щ": "sch",
    "ъ": "", "ы": "y", "ь": "", "э": "e", "ю": "yu", "я": "ya",
}

REGION_CLEANUP = {
    "Саха /Якутия/": "Якутия (Саха)",
    "Ханты-Мансийский Автономный округ - Югра":
        "Ханты-Мансийский автономный округ — Югра",
    "Ямало-Ненецкий Автономный округ": "Ямало-Ненецкий автономный округ",
    "Ненецкий Автономный округ": "Ненецкий автономный округ",
    "Чукотский Автономный округ": "Чукотский автономный округ",
}


def slugify(text: str) -> str:
    out = []
    for ch in text.lower():
        if ch in TRANSLIT:
            out.append(TRANSLIT[ch])
        elif ch.isascii() and ch.isalnum():
            out.append(ch)
        elif ch in " -_":
            out.append("-")
    slug = re.sub(r"-+", "-", "".join(out)).strip("-")
    return slug or "city"


def city_name(row: dict) -> str:
    name = row["city"].strip()
    if name:
        return name

    # Moscow, Saint Petersburg, Sevastopol and some Moscow-region cities
    # have an empty `city` field; the name is at the end of `address`.
    parts = [p.strip() for p in row["address"].split(",") if p.strip()]
    if parts:
        last = parts[-1]
        if last.lower().startswith("г "):
            return last[2:].strip()
        if last.lower().startswith("г."):
            return last[2:].strip()
    if row["area"].strip():
        return row["area"].strip()
    if row["settlement"].strip():
        return row["settlement"].strip()
    return row["address"].strip()


def main() -> None:
    with SRC.open("r", encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))

    cities = []
    for row in rows:
        name = city_name(row)
        region = REGION_CLEANUP.get(row["region"].strip(), row["region"].strip())
        cities.append({
            "name": name,
            "region": region,
            "federal_district": row["federal_district"].strip(),
            "latitude": round(float(row["geo_lat"]), 6),
            "longitude": round(float(row["geo_lon"]), 6),
            "population": int(row["population"] or 0),
            "fias_id": row["fias_id"].strip(),
        })

    # Give the largest city of a duplicated name the clean slug, and append
    # the region slug to the others: kirov, kirov-kaluzhskaya, ...
    by_name = defaultdict(list)
    for city in cities:
        by_name[city["name"]].append(city)

    used = set()
    for name, group in by_name.items():
        group.sort(key=lambda c: (-c["population"], c["region"]))
        base = slugify(name)
        for idx, city in enumerate(group):
            if idx == 0 and base not in used:
                slug = base
            else:
                slug = f"{base}-{slugify(city['region'])}"
                if slug in used:
                    n = 2
                    while f"{slug}-{n}" in used:
                        n += 1
                    slug = f"{slug}-{n}"
            used.add(slug)
            city["id"] = slug

    cities.sort(key=lambda c: (c["name"].casefold(), c["region"]))

    DST.write_text(
        json.dumps(cities, ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8",
    )
    print(f"Prepared {len(cities)} cities -> {DST}")
    print(f"Unique ids: {len({c['id'] for c in cities})}")


if __name__ == "__main__":
    main()
