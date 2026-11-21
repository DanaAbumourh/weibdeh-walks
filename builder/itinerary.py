from builder.walk import read_json

MORNING_START = 5
AFTERNOON_START = 12
SUNSET_START = 16
EVENING_START = 18

MAX_VISIT_FOR_COMPARE = 30


def time_of_day(hour):
    if MORNING_START <= hour < AFTERNOON_START:
        return "morning"
    elif AFTERNOON_START <= hour < SUNSET_START:
        return "afternoon"
    elif SUNSET_START <= hour < EVENING_START:
        return "sunset"
    else:
        return "evening"


def fits_filters(place, interests, time):
    if interests:
        if all(x not in interests for x in place["interests"]):
            return False
    if place["times"]:
        if time not in place["times"]:
            return False
    return True


def score(place, interests):
    """Number of the visitor's interests that this place matches."""
    count = 0
    for interest in interests:
        if interest in place["interests"]:
            count += 1
    return count


def find_options(
    places, minutes, first_leg, interests, tod, current, visited, time_left
):
    options = []

    for i, place in enumerate(places):
        if i in visited:
            continue
        if not fits_filters(place, interests, tod):
            continue
        if current is None:
            walk = first_leg[i]
        else:
            walk = minutes[current][i]
        if walk is None:
            continue
        cost = walk + place["visit_minutes"]
        if cost > time_left:
            continue

        compare_cost = walk + min(place["visit_minutes"], MAX_VISIT_FOR_COMPARE)

        options.append(
            {
                "i": i,
                "score": score(place, interests),
                "walk": walk,
                "cost": cost,
                "compare_cost": compare_cost,
            }
        )

    return options


def pick_best(options):
    best = None
    for option in options:
        if best is None:
            best = option
        elif option["score"] > best["score"]:
            best = option
        # elif option["score"] == best["score"] and option["walk"] < best["walk"]:
        #     best = option
        elif (
            option["score"] == best["score"]
            and option["compare_cost"] < best["compare_cost"]
        ):
            best = option

    return best


def plan_route(places, minutes, first_leg, interests, total_minutes, tod):
    time_left = total_minutes
    current = None
    visited = set()
    route = []

    while True:
        options = find_options(
            places, minutes, first_leg, interests, tod, current, visited, time_left
        )
        best = pick_best(options)
        if best is None:
            break
        place = places[best["i"]]
        route.append(
            {
                "id": place["id"],
                "name": place["name"],
                "walk": best["walk"],
                "visit": place["visit_minutes"],
            }
        )
        time_left -= best["cost"]
        current = best["i"]
        visited.add(best["i"])

    return route


def summarise(route):
    walk_sum = 0
    visit_sum = 0
    for place in route:
        walk_sum += place["walk"]
        visit_sum += place["visit"]
    return {
        "stops": len(route),
        "walk": walk_sum,
        "visit": visit_sum,
        "total": walk_sum + visit_sum,
    }


def check_same_order(places, matrix):
    """Stop if places.json and walk_matrix.json don't list the same places in the same order."""
    place_ids = [place["id"] for place in places]
    if place_ids != matrix["ids"]:
        raise RuntimeError(
            "places.json and walk_matrix.json are out of sync. Run python -m builder walk again."
        )


if __name__ == "__main__":
    places = read_json("docs/places.json")
    matrix = read_json("docs/walk_matrix.json")
    # first_leg = [1, 3, 4, 5, 7, 10, 11, 12, 13, 15, 18, 18, 22]
    # route = plan_route(
    #     places, matrix["minutes"], first_leg, ["art", "food"], 60, "afternoon"
    # )
    # for stop in route:
    #     print(stop)
