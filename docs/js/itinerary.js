// Plans a walking route in the browser.

// Time of day boundaries (hours, 0 to 23)
const MORNING_START = 5;
const AFTERNOON_START = 12;
const SUNSET_START = 16;
const EVENING_START = 18;

// When choosing between equally good places, long visits count as at most this
const MAX_VISIT_FOR_COMPARE = 30;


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


// Can this place be in the route at all?
function fits_filters(place, interests, time) {
  // Interest rule: skipped if the visitor chose no interests
  if (interests.length > 0) {
    const matches = place.interests.some(x => interests.includes(x));
    if (!matches) {
      return false;
    }
  }

  // Time rule: skipped if the place has no times ticked (= any time)
  if (place.times.length > 0) {
    if (!place.times.includes(time)) {
      return false;
    }
  }

  return true;
}


// Number of the visitor's interests that this place matches.
function score(place, interests) {
  let count = 0;
  for (const interest of interests) {
    if (place.interests.includes(interest)) {
      count += 1;
    }
  }
  return count;
}


// All places the visitor could go to next, from where they are now.
function find_options(places, minutes, first_leg, interests, tod, current, visited, time_left) {
  const options = [];

  for (let i = 0; i < places.length; i++) {
    const place = places[i];

    if (visited.has(i)) {
      continue;
    }
    if (!fits_filters(place, interests, tod)) {
      continue;
    }

    let walk;
    if (current === null) {
      walk = first_leg[i];
    } else {
      walk = minutes[current][i];
    }
    if (walk === null) {
      continue;
    }

    const cost = walk + place.visit_minutes;
    if (cost > time_left) {
      continue;
    }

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


// The best option: highest score, then the smallest compare_cost.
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


// Build the whole route once: keep adding the best next stop until nothing fits.
function plan_route(places, minutes, first_leg, interests, total_minutes, tod) {
  let time_left = total_minutes;
  let current = null;
  const visited = new Set();
  const route = [];

  while (true) {
    const options = find_options(places, minutes, first_leg, interests, tod, current, visited, time_left);
    const best = pick_best(options);
    if (best === null) {
      break;
    }

    const place = places[best.i];
    route.push({
      id: place.id,
      name: place.name,
      walk: best.walk,
      visit: place.visit_minutes,
    });

    time_left -= best.cost;
    current = best.i;
    visited.add(best.i);
  }

  return route;
}


// Totals for a route.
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


// Stop if places.json and walk_matrix.json don't list the same places in the same order.
function check_same_order(places, matrix) {
  const place_ids = places.map(place => place.id);
  const same = place_ids.length === matrix.ids.length &&
               place_ids.every((id, i) => id === matrix.ids[i]);
  if (!same) {
    throw new Error("places.json and walk_matrix.json are out of sync. Run python -m builder walk again.");
  }
}