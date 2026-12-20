# Weibdeh Walks

A small web app that plans a walking route through the hidden spots of
Jabal Al-Weibdeh, Amman. I collected every place on foot.

**Status:** in development. Listening to each stop in English, Arabic
or French is planned.

## How to use it

1. Tick what you like: history, food, views, art, quiet, shopping or nightlife.
2. Choose how long you have, from 1 to 3 hours.
3. Tap the map, or press "Use my location", to set your start point.
4. Press "Build route".

The stops show up on the map as numbers, with a list under the form.
Tap a stop to see its photos and story, or "Walk there" to get directions in Google Maps.

## How the route is planned

From your start point, the app keeps adding the best next stop until
your time runs out:

- A place only counts if it matches one of your interests and suits the
  time of day (morning, afternoon, sunset or evening). If you don't pick
  any interests, every place counts.
- The place that matches the most interests wins. If two places tie,
  the one that takes less time (walk plus visit) wins.
- Each stop uses up the walk there plus the visit.

The route ends at the last stop. It doesn't loop back to the start.

## What's in the repo

- `docs/` is the web app: plain HTML and JavaScript with a Leaflet map.
- `builder/` is Python that makes the app's data:
  - `export` reads the places from the GeoPackage and writes
    `docs/places.json`, with small copies of the photos in `docs/photos/`.
  - `walk` gets the walking times between all places and writes
    `docs/walk_matrix.json`.
- `data/weibdeh.gpkg` is the GeoPackage with all the places, collected in QField.

## Running it

```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt

python -m http.server -d docs
```

Then open http://localhost:8000. The page needs a local server, because
it loads its data files with fetch.

## Updating the places

After changing the GeoPackage, run these and commit `data/` and `docs/`:

```
python -m builder export --gpkg data/weibdeh.gpkg
python -m builder walk
```

## Credits

- Map tiles and map data: OpenStreetMap contributors
- Walking times and routes: the FOSSGIS OSRM server
- Map library: Leaflet

## License

Code: MIT (see LICENSE). Place data and photos: CC BY 4.0, Dana AbuMourh.
Map data © OpenStreetMap contributors, available under the ODbL.
