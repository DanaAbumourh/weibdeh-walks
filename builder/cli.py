# cli.py
# The command line for the data builder. Run it from the repo root:
#   python -m builder export   (gpkg -> docs/places.json)
#   python -m builder walk     (places.json -> docs/walk_matrix.json)
# The route planner itself runs in the browser (docs/js/itinerary.js).

import typer
from builder.export import write_json, load_places
from builder.walk import (
    read_json,
    to_coordinate_string,
    is_up_to_date,
    update_matrix,
)

app = typer.Typer()


@app.callback()
def main():
    """Builds the Weibdeh app data."""


@app.command()
def export(
    gpkg: str = "data/sample.gpkg", layer: str = "places", out: str = "docs/places.json"
):
    """Read the gpkg, check every place and write places.json."""
    places = load_places(gpkg, layer)
    write_json(places, out)


@app.command()
def walk(
    places_file: str = "docs/places.json",
    out: str = "docs/walk_matrix.json",
    force: bool = False,
):
    """Fetch walking times between all places and save the matrix."""
    places = read_json(places_file)
    coords = to_coordinate_string(places)

    # Asking the server takes time, so skip it if the places haven't moved.
    if not force and is_up_to_date(out, coords):
        print("walking times are up to date, skipping (use --force to refetch)")
    else:
        update_matrix(places, coords, out)
