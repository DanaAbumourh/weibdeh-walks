import json
import requests
import math
from builder.export import write_json
from datetime import date
from pathlib import Path

BASE_URL = "https://routing.openstreetmap.de/routed-foot/table/v1/driving"
HEADERS = {"User-Agent": "weibdeh-walks/0.1 (github.com/DanaAbumourh/weibdeh-walks)"}


def read_places(path="docs/places.json"):
    with open(path, "r", encoding="utf-8") as file:
        return json.load(file)


def to_coordinate_string(places):
    coords = []
    for place in places:
        coords.append(f"{place['lon']},{place['lat']}")
    return ";".join(coords)


def fetch_matrix(coords, sources=None):
    params = {"annotations": "duration,distance"}
    if sources is not None:
        params["sources"] = sources
    response = requests.get(
        f"{BASE_URL}/{coords}",
        params=params,
        headers=HEADERS,
        timeout=30,
    )
    response.raise_for_status()  # stop if the server sent an HTTP error

    return response.json()


def to_minutes(durations):
    mins_durations = []
    for secs_list in durations:
        mins_list = []
        for secs in secs_list:
            if secs is None:
                mins_list.append(None)
            else:
                mins_list.append(math.ceil(secs / 60))
        mins_durations.append(mins_list)
    return mins_durations


def report_missing(minutes, places):
    """Print a warning for every pair of places with no walking route."""
    missing = 0
    for i, row in enumerate(minutes):
        for j, value in enumerate(row):
            if value is None:
                print(f"no walking route: {places[i]['name']} -> {places[j]['name']}")
                missing += 1
    if missing:
        print(f"{missing} pairs have no route. Check those points in QGIS.")
    return missing


def update_matrix(places, coords, path):
    data = fetch_matrix(coords)
    if data["code"] != "Ok":
        print("OSRM problem:", data.get("message"))
    else:
        minutes = to_minutes(data["durations"])
        write_json(
            data={
                "ids": [place["id"] for place in places],
                "minutes": minutes,
                "metres": data["distances"],
                "coords": coords,
                "source": "FOSSGIS OSRM foot",
                "created": date.today().isoformat(),
            },
            path=path,
        )
        report_missing(minutes, places)


def is_up_to_date(path, coords):
    """True if the matrix file exists and has these exact coordinates."""
    if not Path(path).exists():
        return False
    with open(path, "r", encoding="utf-8") as file:
        matrix_data = json.load(file)
    return matrix_data.get("coords") == coords


def first_leg_minutes(start_lat, start_lon, coords):
    first = f"{start_lon},{start_lat}"
    coords_string = f"{first};{coords}"
    data = fetch_matrix(coords_string, sources="0")
    if data["code"] != "Ok":
        raise RuntimeError(f"OSRM problem: {data.get('message')}")
    else:
        row = data["durations"][0][1:]
        return to_minutes([row])[0]


if __name__ == "__main__":
    places_file = "docs/places.json"
    walk_matrix_file = "docs/walk_matrix.json"
    places = read_places(places_file)
    coords = to_coordinate_string(places)

    if is_up_to_date(walk_matrix_file, coords):
        print("walking times are up to date, skipping")
    else:
        update_matrix(places, coords, walk_matrix_file)

    first = first_leg_minutes(31.9595, 35.9180, coords)
    print(first, len(first))
