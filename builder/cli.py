import typer
from builder.export import write_json, load_places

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
