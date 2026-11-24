// itinerary.js
// The route planning rules. Given the visitor's start, interests, time and the time of day,
// it picks the stops one by one and returns them in order.
// It doesn't touch the page or the map: app.js does that and calls these functions.


// ---------- Settings ----------

// Where each part of the day starts (hours, 0 to 23).
// Anything from 18:00 until 04:59 counts as evening.
const MORNING_START = 5;
const AFTERNOON_START = 12;
const SUNSET_START = 16;
const EVENING_START = 18;

// When two places are equally good, we prefer the "cheaper" one (walk + visit).
// Long visits are counted as at most 30 minutes in that comparison only,
// so a long gallery visit isn't always pushed out of the route.
const MAX_VISIT_FOR_COMPARE = 30;


// ---------- Small helpers ----------

// Turn an hour (0 to 23) into "morning", "afternoon", "sunset" or "evening".
function time_of_day(hour) {
  if (MORNING_START <= hour && hour < AFTERNOON_START) {
    return "morning";
  } else if (AFTERNOON_START <= hour && hour < SUNSET_START) {
    return "afternoon";
  } else if (SUNSET_START <= hour && hour < EVENING_START) {
    return "sunset";
  } else {
    return "evening";
  }
}

// Can this place be in the route at all? Two rules, both must pass.
function fits_filters(place, interests, time) {
  // Interest rule: the place must match at least one of the visitor's interests.
  // If the visitor didn't choose any interests, every place passes this rule.
  if (interests.length > 0) {
    const matches = place.interests.some(x => interests.includes(x));
    if (!matches) {
      return false;
    }
  }

  // Time rule: the place must be good for this time of day.
  // If the place has no times ticked, it's good at any time.
  if (place.times.length > 0) {
    if (!place.times.includes(time)) {
      return false;
    }
  }

  return true;
}

// How many of the visitor's interests this place matches. More is better.
function score(place, interests) {
  let count = 0;
  for (const interest of interests) {
    if (place.interests.includes(interest)) {
      count += 1;
    }
  }
  return count;
}


// ---------- Choosing the next stop ----------

// Every place the visitor could go to next, from where they are now.
// current is null while they're still at the start point,
// otherwise it's the position of the last stop in the places list.
function find_options(places, minutes, first_leg, interests, tod, current, visited, time_left) {
  const options = [];

  for (let i = 0; i < places.length; i++) {
    const place = places[i];

    // Skip places already in the route.
    if (visited.has(i)) {
      continue;
    }
    // Skip places that don't match the interests or the time of day.
    if (!fits_filters(place, interests, tod)) {
      continue;
    }

    // Walking minutes to this place: from the start point (live from OSRM)
    // for the first stop, from the walking matrix after that.
    let walk;
    if (current === null) {
      walk = first_leg[i];
    } else {
      walk = minutes[current][i];
    }
    // null means there's no walking route to this place.
    if (walk === null) {
      continue;
    }

    // The real time this stop takes: walking there plus the visit.
    // Skip it if it doesn't fit in the time left.
    const cost = walk + place.visit_minutes;
    if (cost > time_left) {
      continue;
    }

    // The time used only for comparing places (long visits capped at 30 minutes).
    const compare_cost = walk + Math.min(place.visit_minutes, MAX_VISIT_FOR_COMPARE);

    options.push({
      i: i,
      score: score(place, interests),
      walk: walk,
      cost: cost,
      compare_cost: compare_cost,
    });
  }

  return options;
}

// The best option: the highest score first. If two scores are equal,
// the one with the smaller compare_cost wins. Returns null if there are no options.
function pick_best(options) {
  let best = null;
  for (const option of options) {
    if (best === null) {
      best = option;
    } else if (option.score > best.score) {
      best = option;
    } else if (option.score === best.score && option.compare_cost < best.compare_cost) {
      best = option;
    }
  }
  return best;
}


// ---------- Building the whole route ----------

// Plan the route once: keep adding the best next stop until nothing else fits.
// The route ends at the last stop (it doesn't come back to the start).
function plan_route(places, minutes, first_leg, interests, total_minutes, tod) {
  let time_left = total_minutes;
  let current = null;        // null = still at the start point
  const visited = new Set(); // positions of places already in the route
  const route = [];

  while (true) {
    const options = find_options(places, minutes, first_leg, interests, tod, current, visited, time_left);
    const best = pick_best(options);
    if (best === null) {
      break; // nothing else fits, so the route is done
    }

    // Add the chosen place to the route.
    const place = places[best.i];
    route.push({
      id: place.id,
      name: place.name,
      walk: best.walk,
      visit: place.visit_minutes,
    });

    // Use up its real time, and move there.
    time_left -= best.cost;
    current = best.i;
    visited.add(best.i);
  }

  return route;
}

// Totals for a route: number of stops, walking minutes, visiting minutes, and both together.
function summarise(route) {
  let walk_sum = 0;
  let visit_sum = 0;
  for (const stop of route) {
    walk_sum += stop.walk;
    visit_sum += stop.visit;
  }
  return {
    stops: route.length,
    walk: walk_sum,
    visit: visit_sum,
    total: walk_sum + visit_sum,
  };
}


// ---------- Safety check ----------

// The planner relies on places.json and walk_matrix.json listing the same places
// in the same order (row 3 of the matrix must be place 3).
// If they don't match, stop with a clear message instead of planning wrong routes.
function check_same_order(places, matrix) {
  const place_ids = places.map(place => place.id);
  const same = place_ids.length === matrix.ids.length &&
    place_ids.every((id, i) => id === matrix.ids[i]);
  if (!same) {
    throw new Error("places.json and walk_matrix.json are out of sync. Run python -m builder walk again.");
  }
}