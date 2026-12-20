// app.js
// Everything the visitor sees and clicks on the page: the map, the place markers,
// the start point, and the "Build route" button.
// The route planning rules themselves live in itinerary.js, which is loaded before this file.

import { LeafletMap, TileLayer, CircleMarker, Marker, DivIcon, Polyline } from 'leaflet';


// ---------- The map ----------

// Create the map inside <div id="map"> and open it on Jabal Al-Weibdeh.
// Leaflet wants [lat, lon]. 16 is the zoom level (a few streets around).
const map = new LeafletMap('map')
    .setView([31.957, 35.924], 16);

// The background map images (tiles) come from OpenStreetMap.
// Their licence asks us to always show the credit line in the corner.
map.addLayer(new TileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 19,
    attribution: '&copy; <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a> contributors'
}));


// ---------- Load the data made by the Python builder ----------

// The list of places, and the walking minutes between every pair of places.
const places = await (await fetch("places.json")).json();
const matrix = await (await fetch("walk_matrix.json")).json();

// Stop here with a clear error if the two files don't list the same places in the same order.
check_same_order(places, matrix);


// ---------- Show every place on the map ----------

// One colour per kind of place. Similar kinds share a colour so the map stays calm.
const CATEGORY_COLORS = {
    café: "#c0392b",
    restaurant: "#c0392b",
    bakery: "#c0392b",
    bar: "#8e44ad",
    gallery: "#2980b9",
    mural: "#2980b9",
    landmark: "#7f8c8d",
    stairway: "#16a085",
    viewpoint: "#16a085",
    shop: "#d35400",
    stay: "#2c3e50",
};

// A small coloured circle for each place. Tapping it shows the place name.
for (const place of places) {
    const color = CATEGORY_COLORS[place.category] || "#555555"; // grey if the category is unknown

    const marker = new CircleMarker([place.lat, place.lon], {
        radius: 8,
        color: "white",
        weight: 2,
        fillColor: color,
        fillOpacity: 0.9,
    });

    marker.bindPopup(place.name);

    // Tapping the circle also opens the details panel.
    marker.on("click", () => show_stop(place));

    map.addLayer(marker);
}


// ---------- The start point ----------

// The area the app covers. A start point outside it is refused.
const BBOX = { minLat: 31.948, maxLat: 31.966, minLon: 35.910, maxLon: 35.938 };

let start = null;        // the chosen start point, or null if none yet
let startMarker = null;  // the yellow circle that shows the start on the map
let routeLayers = [];    // the numbered markers and the line of the current route, so we can remove them later

// Save a new start point and show it on the map.
function set_start(lat, lon) {
    const inside = BBOX.minLat <= lat && lat <= BBOX.maxLat &&
        BBOX.minLon <= lon && lon <= BBOX.maxLon;
    if (!inside) {
        document.getElementById("start-status").textContent =
            "That point is outside Jabal Al-Weibdeh. Tap the map inside the area instead.";
        return;
    }

    start = { lat: lat, lon: lon };

    // First time: create the yellow circle. After that: just move it.
    if (startMarker === null) {
        startMarker = new CircleMarker([lat, lon], { radius: 10, color: "black", weight: 3, fillColor: "yellow", fillOpacity: 1 });
        map.addLayer(startMarker);
    } else {
        startMarker.setLatLng([lat, lon]);
    }

    document.getElementById("start-status").textContent = "Start point set.";
}

// Way 1: the visitor taps the map. (Leaflet calls the longitude "lng" here.)
map.on("click", (event) => {
    set_start(event.latlng.lat, event.latlng.lng);
});

// Way 2: the visitor presses "Use my location".
// The browser asks for permission first. This only works on https or on localhost.
document.getElementById("locate").addEventListener("click", () => {
    document.getElementById("start-status").textContent = "Finding your location...";
    navigator.geolocation.getCurrentPosition(
        // It worked: use the position.
        (position) => set_start(position.coords.latitude, position.coords.longitude),
        // It failed or the visitor said no: ask them to tap the map instead.
        () => {
            document.getElementById("start-status").textContent =
                "Couldn't get your location. Tap the map to choose a start point instead.";
        },
        { enableHighAccuracy: true, timeout: 10000 } // give up after 10 seconds
    );
});


// ---------- Talking to the OSRM walking server ----------

// "table" gives walking times between points. "route" gives the actual path along the streets.
// The URLs say "driving", but this server only does walking routes.
const OSRM_URL = "https://routing.openstreetmap.de/routed-foot/table/v1/driving";
const OSRM_ROUTE_URL = "https://routing.openstreetmap.de/routed-foot/route/v1/driving";

// Send one request to OSRM and return its answer. Throws an error if anything goes wrong.
async function ask_osrm(url) {
    const response = await fetch(url, {
        signal: AbortSignal.timeout(10000), // give up after 10 seconds
    });
    if (!response.ok) {
        throw new Error(`HTTP ${response.status}`);
    }

    const data = await response.json();
    if (data.code !== "Ok") {
        throw new Error(`OSRM problem: ${data.message}`);
    }
    return data;
}

// Walking minutes from the start point to every place, in the same order as places.json.
// A null means there is no walking route to that place.
async function first_leg_minutes(start, places) {
    // The start goes first, then every place. OSRM wants "lon,lat", joined with ";".
    const coords = [`${start.lon},${start.lat}`]
        .concat(places.map(p => `${p.lon},${p.lat}`))
        .join(";");

    // sources=0 means: only give me the times from the first point (the start).
    const data = await ask_osrm(`${OSRM_URL}/${coords}?sources=0&annotations=duration`);

    // We get one row of seconds. Drop the first value (start to itself),
    // then turn seconds into minutes, rounded up. Keep null as null.
    const row = data.durations[0].slice(1);
    return row.map(secs => (secs === null ? null : Math.ceil(secs / 60)));
}

// The start point and every stop, in route order, as [lat, lon] pairs.
function route_points(start, route) {
    const points = [[start.lat, start.lon]];
    for (const stop of route) {
        const place = find_place(stop.id);
        points.push([place.lat, place.lon]);
    }
    return points;
}

// Ask OSRM for the walking path through those points, following the real streets.
async function street_line(points) {
    const coords = points.map(([lat, lon]) => `${lon},${lat}`).join(";");
    const data = await ask_osrm(`${OSRM_ROUTE_URL}/${coords}?overview=full&geometries=geojson`);

    // OSRM gives [lon, lat] but Leaflet wants [lat, lon], so swap each pair.
    return data.routes[0].geometry.coordinates.map(([lon, lat]) => [lat, lon]);
}


// ---------- The place details panel ----------

// Show one text block, or hide it if the text is empty.
function fill_block(blockId, textId, text) {
    const block = document.getElementById(blockId);
    if (text) {
        document.getElementById(textId).textContent = text;
        block.hidden = false;
    } else {
        block.hidden = true;
    }
}

// Show all the photos of a place, side by side.
function show_photos(place) {
    const strip = document.getElementById("stop-photos");
    strip.replaceChildren(); // remove the photos of the previous place

    for (const path of place.photos) {
        const photo = document.createElement("img");
        photo.src = path;
        photo.alt = place.name;
        // If a photo can't be loaded, remove it instead of showing a broken image.
        photo.addEventListener("error", () => photo.remove());
        strip.append(photo);
    }
}

// Open the details panel for one place.
function show_stop(place) {
    document.getElementById("stop-name").textContent = place.name;

    show_photos(place);
    fill_block("stop-what-block", "stop-what", place.what_it_is);
    fill_block("stop-why-block", "stop-why", place.why_nice);
    fill_block("stop-story-block", "stop-story", place.local_story);
    fill_block("stop-tip-block", "stop-tip", place.tip);

    // Show the panel and scroll down to it, so it's visible on a phone.
    const view = document.getElementById("stop-view");
    view.hidden = false;
    view.scrollIntoView({ behavior: "smooth" });
}

// The Close button hides the panel again.
document.getElementById("stop-close").addEventListener("click", () => {
    document.getElementById("stop-view").hidden = true;
});


// ---------- Showing the route ----------

// Look up a place by its id.
function find_place(id) {
    return places.find(place => place.id === id);
}

// Remove the numbers and the line of the previous route, if there was one.
function clear_route() {
    for (const layer of routeLayers) {
        map.removeLayer(layer);
    }
    routeLayers = [];
}

// Put a numbered circle (1, 2, 3...) on each stop, in route order.
function draw_stops(route) {
    route.forEach((stop, n) => {
        const place = find_place(stop.id);
        const numbered = new Marker([place.lat, place.lon], {
            icon: new DivIcon({ className: "stop-number", html: String(n + 1), iconSize: [26, 26] }),
        });
        numbered.bindPopup(place.name);
        numbered.on("click", () => show_stop(place));

        map.addLayer(numbered);
        routeLayers.push(numbered);
    });
}

// Draw the route line. Real streets if OSRM answers, dashed straight lines if not.
async function draw_line(route) {
    const points = route_points(start, route);
    let line;
    try {
        // Wait 1 second first: the server allows at most 1 request per second,
        // and we just asked it for the first leg.
        await new Promise(resolve => setTimeout(resolve, 1000));
        const streetPoints = await street_line(points);
        line = new Polyline(streetPoints, { color: "#222", weight: 4, opacity: 0.8 });
    } catch (error) {
        console.error(error);
        line = new Polyline(points, { color: "#222", weight: 3, dashArray: "6 8" });
    }
    map.addLayer(line);
    routeLayers.push(line);

    // Zoom the map so the whole route fits on screen, with a small margin.
    map.fitBounds(line.getBounds(), { padding: [30, 30] });
}

// Make one row of the route list: the name, the minutes and a "Walk there" link.
function stop_row(stop) {
    const place = find_place(stop.id);

    // The stop name is a button that opens its details.
    const nameButton = document.createElement("button");
    nameButton.type = "button";
    nameButton.className = "stop-link";
    nameButton.textContent = stop.name;
    nameButton.addEventListener("click", () => show_stop(place));

    // The walking and visiting minutes, in small grey text under the name.
    const meta = document.createElement("span");
    meta.className = "stop-meta";
    meta.textContent = `Walk ${stop.walk} min, visit ${stop.visit} min`;

    // A link that opens Google Maps with walking directions to this stop.
    // No origin is given, so Google starts from wherever the visitor is when they tap it.
    // Google wants "lat,lon" here (lat first, like Leaflet).
    const walkLink = document.createElement("a");
    walkLink.href = `https://www.google.com/maps/dir/?api=1&destination=${place.lat},${place.lon}&travelmode=walking`;
    walkLink.textContent = "Walk there";
    walkLink.target = "_blank";   // open in a new tab (or the Google Maps app on a phone)
    walkLink.rel = "noopener";    // standard safety setting for links that open a new tab
    walkLink.className = "walk-link";

    // The name and minutes sit together on the left, the link on the right.
    const info = document.createElement("div");
    info.className = "stop-info";
    info.append(nameButton, meta);

    const row = document.createElement("li");
    row.append(info, walkLink);
    return row;
}

// Under the form: a summary line and the numbered list of stops.
function show_results(route, minutes) {
    const summary = summarise(route);
    const summaryLine = document.createElement("p");
    summaryLine.className = "summary";
    summaryLine.textContent = `${summary.stops} stops, walking ${summary.walk} min, visiting ${summary.visit} min, total ${summary.total} of ${minutes} min`;

    const list = document.createElement("ol");
    list.append(...route.map(stop_row));

    document.getElementById("results").replaceChildren(summaryLine, list);
}


// ---------- The "Build route" button ----------

document.getElementById("route-form").addEventListener("submit", async (event) => {
    event.preventDefault(); // stop the browser from reloading the page
    const results = document.getElementById("results");

    // We can't plan anything without a start point.
    if (start === null) {
        document.getElementById("start-status").textContent = "Choose a start point first.";
        return;
    }

    // Read the visitor's choices from the form.
    const interests = [...document.querySelectorAll('input[name="interest"]:checked')].map(box => box.value);
    const minutes = Number(document.querySelector('input[name="minutes"]:checked').value);
    const tod = time_of_day(new Date().getHours()); // morning, afternoon, sunset or evening, from the phone's clock

    results.textContent = "Planning your route...";

    // Ask OSRM how far the start is from every place.
    // If the server doesn't answer, show a kind message. The map keeps working.
    let first_leg;
    try {
        first_leg = await first_leg_minutes(start, places);
    } catch (error) {
        console.error(error); // the real error, for us, in the browser console
        results.textContent = "Couldn't reach the walking-route server right now. Please try again in a minute.";
        return;
    }

    // Plan the route with the rules in itinerary.js.
    const route = plan_route(places, matrix.minutes, first_leg, interests, minutes, tod);

    clear_route();

    if (route.length === 0) {
        results.textContent = "No places match those interests at this time of day. Try other interests or a longer walk.";
        return;
    }

    draw_stops(route);
    await draw_line(route);
    show_results(route, minutes);
});
