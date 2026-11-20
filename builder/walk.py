import json
import requests
import math
from builder.export import write_json
from datetime import date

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


def fetch_matrix(coords):
    response = requests.get(
        f"{BASE_URL}/{coords}",
        params={"annotations": "duration,distance"},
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
            mins_list.append(math.ceil(secs / 60))
        mins_durations.append(mins_list)
    return mins_durations


if __name__ == "__main__":
    places = read_places()
    coords = to_coordinate_string(places)
    data = fetch_matrix(coords)
    if data["code"] != "Ok":
        print("OSRM problem:", data.get("message"))
    else:
        write_json(
            data={
                "ids": [place["id"] for place in places],
                "minutes": to_minutes(data["durations"]),
                "metres": data["distances"],
                "source": "FOSSGIS OSRM foot",
                "created": date.today().isoformat(),
            },
            path="docs/walk_matrix.json",
        )
