# create_schema.py
# Creates an empty GeoPackage with the "places" layer (WGS 84, 29 fields)
# for the Weibdeh app field data.
#
# Usage (from the repo root, venv active):
#   python tools/create_schema.py data/weibdeh.gpkg
#
# It refuses to overwrite an existing file, so your real data is safe.

import sys
from pathlib import Path

import fiona
from fiona.crs import CRS

INTERESTS = ["history", "food", "views", "art", "quiet", "shopping", "nightlife"]
TIMES = ["morning", "afternoon", "sunset", "evening"]

SCHEMA = {
    "geometry": "Point",
    "properties": {
        "name": "str",
        "category": "str",
        "status": "str",
        **{f"int_{i}": "int" for i in INTERESTS},   # 1 / 0
        "hidden_level": "int",                     # 1, 2, 3
        "visit_minutes": "int",                    # 10, 20, 30, 60
        **{f"time_{t}": "int" for t in TIMES},      # 1 / 0
        "price": "str",
        "opening_hours": "str",
        "step_free": "str",
        "what_it_is": "str",
        "why_nice": "str",
        "tip": "str",
        "local_story": "str",
        "ok_to_list": "str",
        "photo_1": "str",                          # relative path, e.g. DCIM/x.jpg
        "photo_2": "str",
        "photo_3": "str",
        "notes": "str",
        "collected_at": "str",                     # yyyy-MM-dd HH:mm
    },
}


def main():
    if len(sys.argv) != 2:
        print("Usage: python tools/create_schema.py <output.gpkg>")
        sys.exit(1)

    out = Path(sys.argv[1])
    if out.exists():
        print(f"{out} already exists. Not overwriting it.")
        sys.exit(1)

    out.parent.mkdir(parents=True, exist_ok=True)
    with fiona.open(out, "w", driver="GPKG", layer="places",
                    crs=CRS.from_epsg(4326), schema=SCHEMA):
        pass

    print(f"Created {out} with layer 'places' and {len(SCHEMA['properties'])} fields.")


if __name__ == "__main__":
    main()
