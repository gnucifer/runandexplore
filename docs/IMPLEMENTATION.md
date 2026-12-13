# Implementation checklist

- [x] Establish a paper-and-ink travel journal, shared palette, map and backpack cat.
- [x] Route between searched, saved, located or map-picked endpoints. Decode legs and compare paces.
- [x] Give each endpoint an explicit map picker with an on-map prompt, cancellation and a return to the selected field’s controls. Picking uses local coordinates.
- [x] Search the original corridor and destination separately. Surface coverage and bath evidence.
- [x] Select and reorder stops, compare with the baseline, export and follow an itinerary.
- [x] Verify a mocked journey, mobile layout and deployment. Record limitations.

Use one synchronous Flask process, transient browser journey state and a bounded process-local geocoding cache. Keep geometry, routing and discovery independent of HTTP handlers. Overpass and Valhalla have separate budgets from address lookup. Use OpenStreetMap throughout. The intended Google-derived routing and export workflow lacks clear permission under EEA terms.

## Implemented decisions

- The header displays the configurable `SUITE_NAME`. The app and its GPX exports use Run & Explore.

- The Leaflet map, endpoint editor, comparison and bath evidence panels share paper, forest, matcha, lavender and sakura tokens. The local SVG cover shows a dry January morning in Tokyo. The cover pairs Tatiana’s Andean vizcacha and plum scarf with David’s red squirrel and yellow backpack. Miso remains the original cat in the journey editor. On narrow phones the streetscape sits below the title so both companions stay visible. The mascot reacts to taps and completed routes, with a reduced-motion override.
- The web layer validates JSON and requires a same-origin custom request header. Routing, geometry, provider transport and tag matching live in separate Python modules. Browser modules manage map rendering and journey edits. Only manually saved places persist in the browser.
- A discovery operation attempts at most one corridor query and one destination query, each capped at 160 candidates plus a truncation sentinel. The bath query uses a bounding box and filters its corners by destination distance locally, with a circular provider query near poles or the antimeridian. Sparse query geometry carries a 46 m allowance. Final inclusion and route position use the original segments in local metric coordinates. Dense markers cluster in screen space. While discovery runs, the search button displays progress and blocks repeat submissions. The map can still be panned and zoomed, and search failures appear beside the button.
- Recalculating requests one multi-leg pedestrian route. Only the leg after a chosen bath uses walking pace. Failed requests preserve the previous route. Dirty selections disable export. Suggestions test one nearby discovery, favouring a fresh category, and require explicit acceptance after a routed budget check.
- Tailwind, DaisyUI and Leaflet are built or copied locally. Gunicorn serves the Python application behind the existing reverse proxy. The Docker image needs no Node runtime.

- Docker Compose runs discovery against a private Overpass service with a persistent regional snapshot. First startup imports the Geofabrik Kantō extract by default. Existing Tokyo installations can migrate using the new volume procedure in the README. Git deployments fast-forward and rebuild the app while reusing the database. Region changes and snapshot refreshes can use a separate volume for rollback.

## Operational limits and remaining work

- Configure a permitted production routing host, provider identification and the HTTPS/authentication proxy at deployment. The example demo endpoint has fair-use limits. Public services have no availability guarantee.
- Facility details depend on volunteer tags. Gym access, towel rental, tattoos, gender arrangements and private use often need a call to the venue. Representative centres can be far from entrances.
- Short local routes use a metric approximation. Suggestions test one candidate per request. A rejected candidate does not exhaust all possible itineraries.
- Rated discovery remains deferred pending an appropriate data source and licensing. Provider policies, routing preset mappings and setup are recorded in [the README](../README.md).

## Verification

Eight offline Python tests cover coordinate precision, degenerate segments, corridor filtering, result caps, partial failures, per-search status, HTTP 502 responses, provider throttling, input bounds and a multi-leg journey. Chromium checked 390 px and 1280 px layouts, reduced motion, route edits, rejected and accepted detour suggestions, failure recovery and downloaded GPX contents. The Docker image built and served the planner and health endpoint through Gunicorn in an isolated container. Live provider availability and the private reverse proxy are deployment checks.

An isolated Compose deployment imported the actual BBBike Tokyo snapshot (2.6 GB indexed). A Flask search near Ueno Park returned three route discoveries and 34 destination bath candidates before and after recreating Overpass with the same volume. A temporary Git remote verified fast-forward deployment and preservation of local settings.
