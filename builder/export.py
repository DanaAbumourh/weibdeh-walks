import fiona

GPKG = "data/sample.gpkg"
LAYER = "places"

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


def read_features(path, layer):
    # return features as a list
    with fiona.open(path, layer=layer) as src:
        return list(src)
        
def ticked(props, field_dict):
    # returns a list of ticked fields
    labels = []
    for field, label in field_dict.items():
        if props[field]:
            labels.append(label)
    return labels


def to_place(feat):
    # return feature as a clean place
    props = feat.properties

    x, y = feat.geometry.coordinates
    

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
        "lat": round(y, 6),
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
    
if __name__ == "__main__":
    feats = read_features(GPKG, LAYER)
    for feat in feats:
        place = to_place(feat)
        print(place)

