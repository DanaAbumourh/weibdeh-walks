import typer
from builder.export import write_json, load_places
from builder.walk import (
    read_json,
    to_coordinate_string,
    is_up_to_date,
    update_matrix,
    # first_leg_minutes,
)

# from builder.itinerary import time_of_day, plan_route, summarise, check_same_order
# from datetime import datetime
# import requests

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

    if not force and is_up_to_date(out, coords):
        print("walking times are up to date, skipping (use --force to refetch)")
    else:
        update_matrix(places, coords, out)


# @app.command()
# def plan(
#     lat: float = 31.9595,
#     lon: float = 35.9180,
#     minutes: int = 60,
#     interests: str = "",
#     hour: int = -1,
# ):

#     if minutes not in [60, 90, 120, 180]:
#         typer.echo("Choose a valid trip duration.")
#         raise typer.Exit()

#     interests_list = [x.strip() for x in interests.split(",") if x.strip()]

#     if hour == -1:
#         hour = datetime.now().hour
#     tod = time_of_day(hour)

#     places = read_json("docs/places.json")
#     matrix = read_json("docs/walk_matrix.json")

#     check_same_order(places, matrix)

#     try:
#         first_leg = first_leg_minutes(lat, lon, to_coordinate_string(places))
#     except (requests.RequestException, RuntimeError) as error:
#         print(
#             "Couldn't reach the walking-route server right now. Please try again in a minute."
#         )
#         print(f"(details: {error})")
#         raise typer.Exit(code=1)

#     route = plan_route(
#         places, matrix["minutes"], first_leg, interests_list, minutes, tod
#     )
#     summary = summarise(route)

#     print(
#         f"Route for {minutes} min, interests: {', '.join(interests_list) or 'any'} ({tod})"
#     )

#     if not route:
#         print(
#             "No places match those interests at this time of day. Try other interests or a longer walk."
#         )
#         return

#     for n, stop in enumerate(route, start=1):
#         print(
#             f"{n}. {stop['name']} - walk {stop['walk']} min, visit {stop['visit']} min"
#         )

#     summary = summarise(route)
#     print(
#         f"{summary['stops']} stops, walking {summary['walk']} min, visiting {summary['visit']} min, total {summary['total']} of {minutes} min"
#     )
