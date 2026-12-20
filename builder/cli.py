# cli.py
# The command line for the data builder. Run it from the repo root:
#   python -m builder export --gpkg path/to/weibdeh.gpkg
#     (gpkg -> docs/places.json and docs/photos/)
#   python -m builder walk
#     (places.json -> docs/walk_matrix.json)
# The route planner itself runs in the browser (docs/js/itinerary.js).

from pathlib import Path

import typer
from builder.export import write_json, load_places
from builder.photos import export_photos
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
    gpkg: str = typer.Option(...),  # "..." means it must be given
    layer: str = "places",
    out: str = "docs/places.json",
):
    """Read the gpkg, check every place, and write places.json and the photos."""
    places = load_places(gpkg, layer)

    # Photo paths in the gpkg start from the folder the gpkg is in.
    export_photos(places, Path(gpkg).parent, Path(out).parent / "photos")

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
