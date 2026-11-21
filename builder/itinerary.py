from builder.walk import read_json

MORNING_START = 5
AFTERNOON_START = 12
SUNSET_START = 16
EVENING_START = 18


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
        options.append(
            {
                "i": i,
                "score": score(place, interests),
                "walk": walk,
                "cost": cost,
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
        elif option["score"] == best["score"] and option["walk"] < best["walk"]:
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


if __name__ == "__main__":
    places = read_json("docs/places.json")
    matrix = read_json("docs/walk_matrix.json")
    # first_leg = [1, 3, 4, 5, 7, 10, 11, 12, 13, 15, 18, 18, 22]
    # route = plan_route(
    #     places, matrix["minutes"], first_leg, ["art", "food"], 60, "afternoon"
    # )
    # for stop in route:
    #     print(stop)
