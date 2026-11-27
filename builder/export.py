# export.py
# Reads the places collected in QGIS / QField (a GeoPackage), checks each one,
# and writes the good ones to docs/places.json for the web app.

import fiona
import json

# The gpkg stores each interest and time as a 1/0 field.
# These map the field name to the word the app uses.
INTERESTS = {
    "int_history": "history",
    "int_food": "food",
    "int_views": "views",
    "int_art": "art",
    "int_quiet": "quiet",
    "int_shopping": "shopping",
    "int_nightlife": "nightlife",
}
TIMES = {
    "time_morning": "morning",
    "time_afternoon": "afternoon",
    "time_sunset": "sunset",
    "time_evening": "evening",
}

PHOTO_FIELDS = ["photo_1", "photo_2", "photo_3"]

# The area the app covers. A place outside it is an error.
# Keep it the same as BBOX in docs/js/app.js.
WEIBDEH_GEOM = {
    "min_lat": 31.948,
    "max_lat": 31.966,
    "min_lon": 35.910,
    "max_lon": 35.938,
}


def read_features(path, layer):
    """Return every feature in the layer as a list."""
    with fiona.open(path, layer=layer) as src:
        return list(src)


def ticked(props, field_dict):
    """Return the labels of the fields that are ticked (1)."""
    labels = []
    for field, label in field_dict.items():
        if props[field]:
            labels.append(label)
    return labels


def to_place(feat):
    """Turn one gpkg feature into a plain place dict for the app."""
    props = feat.properties

    # A point's coordinates are (x, y), which means (lon, lat).
    x, y = feat.geometry.coordinates

    # Keep only the photo fields that have a value.
    photos = []
    for photo_field in PHOTO_FIELDS:
        value = props[photo_field]
        if value:
            photos.append(value)

    times = ticked(props, TIMES)
    interests = ticked(props, INTERESTS)

    return {
        "id": feat.id,
        "name": props["name"],
        "category": props["category"],
        "lat": round(y, 6),  # 6 decimals is about 10 cm, plenty
        "lon": round(x, 6),
        "interests": interests,
        "times": times,
        "hidden_level": props["hidden_level"],
        "visit_minutes": props["visit_minutes"],
        "photos": photos,
        "status": props["status"],
        "ok_to_list": props["ok_to_list"],
        "price": props["price"],
        "opening_hours": props["opening_hours"],
        "step_free": props["step_free"],
        "what_it_is": props["what_it_is"],
        "why_nice": props["why_nice"],
        "tip": props["tip"],
        "local_story": props["local_story"],
    }


def check_place(place):
    """Return a list of (level, message) problems for one place.

    Levels:
      error   - the place is broken and is left out
      skip    - the place is fine but shouldn't be listed
      warning - the place is kept, but something is missing
    """
    problems = []

    if not place["name"]:
        problems.append(("error", "place has no name"))
    if place["ok_to_list"] not in ["yes", "public"]:
        problems.append(("skip", "it's not okay to list"))
    if place["status"] == "closed":
        problems.append(("skip", "place is closed"))
    if not place["interests"]:
        problems.append(("warning", "no interests ticked"))
    if not place["what_it_is"]:
        problems.append(("warning", "no info about what it is"))
    if not (
        WEIBDEH_GEOM["min_lat"] <= place["lat"] <= WEIBDEH_GEOM["max_lat"]
        and WEIBDEH_GEOM["min_lon"] <= place["lon"] <= WEIBDEH_GEOM["max_lon"]
    ):
        problems.append(("error", "place falls outside Al Weibdeh boundaries"))

    return problems


def load_places(gpkg, layer):
    """Read, convert and check every place. Print a report and return the kept places."""
    feats = read_features(gpkg, layer)

    kept = []
    skipped = 0
    errors = 0
    warnings = 0

    for feat in feats:
        place = to_place(feat)
        problems = check_place(place)
        label = place["name"] or f"id {place['id']}"  # use the id if there's no name

        # One line per problem, lined up in columns.
        for level, message in problems:
            print(f"{label:<20} | {level:<7} | {message}")

        # Count the place once. An error beats a skip.
        # Warnings don't stop a place from being kept.
        levels = [level for level, message in problems]
        if "warning" in levels:
            warnings += 1
        if "error" in levels:
            errors += 1
        elif "skip" in levels:
            skipped += 1
        else:
            kept.append(place)

    print()
    print(
        f"read {len(feats)} | kept {len(kept)} | skipped {skipped} "
        f"| errors {errors} | warnings {warnings}"
    )
    return kept


def write_json(data, path):
    """Save data as readable JSON. Arabic text is kept as is, not escaped."""
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
