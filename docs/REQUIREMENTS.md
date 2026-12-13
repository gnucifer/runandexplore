# Run & Explore — Functional requirements

## 1. Purpose and scope

Build a private, mobile-friendly application for two people exploring Japan together. Running is a means of transportation and discovery, not athletic performance tracking. The typical workflow is to run 5–10 km from accommodation to an interesting neighbourhood, visit discoveries along the way, shower or bathe near the destination, change clothes, and continue exploring on foot.

The application must support location selection, pedestrian routing, route-corridor discovery, bathing-facility discovery, interactive waypoint selection, route comparison and GPX export. It should work outside Tokyo and Japan without geographical assumptions in the core logic.

Follow the engineering conventions in `../AGENTS.md` and the visual direction in `DESIGN.md`. Use Python 3, Flask as a thin HTTP interface, Requests, Jinja2, vanilla JavaScript, optional HTMX where useful, Tailwind CSS/DaisyUI, Leaflet, Valhalla, OpenStreetMap/Overpass, Gunicorn and Docker Compose. Google Places API (New) is an optional additional provider subject to licensing. Keep implementation compact and avoid unnecessary dependencies, frameworks, persistence and abstractions.

## 2. Starting point and destination

- Configurable default starting address: `1-chōme-29-4 Wada, Suginami City, Tokyo Prefecture 166-0012, Japan`. Supply this through local configuration rather than committing a personal accommodation address to source control.
- Select either endpoint by address or place-name search, browser geolocation with explicit permission, map click, coordinates or saved locations.
- Allow reversing endpoints and editing either location before recalculation.
- Use a configurable geocoding provider. Evaluate suitable OSM-based services; optionally support Google Geocoding subject to its terms.
- Respect provider rules for autocomplete, caching and request frequency. Show ambiguous matches for selection rather than silently choosing a wrong location.

## 3. Valhalla routing

- Use pedestrian costing and a configurable Valhalla endpoint, supporting permitted hosted services or self-hosting.
- Support start/end locations, intermediate waypoints, complete decoded route geometry, distance, turn-by-turn directions where available, alternative routes and elevation information where supported.
- Decode the documented geometry precision and coordinate ordering correctly; concatenate multi-leg geometry without duplicating boundaries.
- Calculate estimated running time from routed distance and configurable pace (default 6 min/km), separately from Valhalla's pedestrian time. Provide a configurable walking pace (suggested default 12 min/km).
- Offer simple presets: Direct, Pleasant running route, Avoid hills and stairs. Investigate actual supported pedestrian costing options for pedestrian paths, major roads, hills, stairs, unpaved paths and residential streets. Document mappings and limitations; do not invent unsupported parameters or imply that a route is necessarily scenic or safe.
- Treat routing failure, disconnected paths and snapped endpoints explicitly.

## 4. Discover places along the route

Search within a configurable corridor following the actual route, not one large circle around its midpoint. Default half-width: 300 m on each side; offer 100, 250, 300, 500 and 1,000 m.

Offer individual categories and useful presets. Categories include Shinto shrines, Buddhist temples, parks and gardens, viewpoints, rivers and waterfronts, historical sites, monuments, architecture, shopping streets, cafés, restaurants, vegan-friendly establishments, independent shops, record shops, rock/alternative music venues, public toilets, drinking water, convenience stores, baths and showers. Avoid overwhelming users with irrelevant results.

### OpenStreetMap / Overpass

Use Overpass as the primary discovery provider. Investigate and document suitable OSM tag mappings. Prefer linestring-based `around` queries where supported. Simplify geometry for external queries only where appropriate, accounting for simplification error so the intended corridor is not inadvertently narrowed. Keep original geometry for filtering. Bound expensive queries and make the endpoint configurable. Handle incomplete tags, nodes, ways and relations, and distinguish representative centres from actual entrances or geometry when relevant.

### Optional Google Places

Where applicable terms clearly allow it, support Nearby Search and Text Search, multiple Japanese/English search terms, ratings, review counts, raw/weighted sorting, place-ID deduplication, Google Maps links and request budgets. Particularly useful categories include restaurants, cafés, bars, record shops and bathing facilities.

Investigate Search Along Route without assuming support for externally generated Valhalla pedestrian routes. If appropriate and permitted, use a bounded number of overlapping search areas along the route. Sample by cumulative route distance, choose circle spacing/radii intelligently, account for bends, deduplicate results and apply point-to-route filtering. Report incomplete coverage and capped results rather than promising exhaustiveness. Do not enable this integration unless the combined use, map presentation and derived calculations are permitted.

## 5. Geographic calculations

For each candidate, compute distance to the nearest point on the route, approximate cumulative distance along the route and distance from the destination. Measure against route segments, not only vertices. Use a suitable metric projection or established geographic library; do not treat degrees as metres. Keep coordinate order explicit at API boundaries.

Distinguish straight-line distance, approximate detour and actual additional routed distance. Use inexpensive geometry to shortlist candidates and request actual detours only for selected or a bounded number of promising candidates. Keep functions independently testable. Handle loops, repeated vertices and degenerate segments deterministically.

## 6. Shower and bathing facilities

This is a core feature. Search near the destination (default radius 1 km, configurable) for sentō, onsen, super sentō, public showers, running stations with showers/lockers, gyms offering day passes, sports centres and other suitable washing/changing facilities.

Use OSM tags and optional permitted multilingual text discovery. Useful Japanese terms:

- 銭湯 — public bathhouse
- スーパー銭湯 — super sentō
- 温泉 — hot spring
- 日帰り温泉 — day-use hot spring
- シャワー / シャワー施設 — shower facilities
- ランニングステーション / ランステ — running station
- シャワー ロッカー — shower and lockers
- ビジター利用 ジム — gym with visitor access

Prioritise running stations, shower-only facilities, traditional baths, private facilities and inexpensive options according to user preferences.

Where available, display name/type, distance from destination and original route, opening hours, admission price, day-visitor access, shower availability, lockers, changing facilities, towel rental, separate male/female facilities, private options, tattoo restrictions, official website and ratings/review counts where permitted. Show direct links for verification.

Represent unknown attributes explicitly. Do not infer public access from the existence of a gym or hotel bath. Distinguish confirmed information from unverified search matches; show provenance where available. Explain relevant bathing customs concisely (traditional public baths typically involve nudity and separate facilities). Do not assume a private bath allows swimwear or two visitors. No facility should be presented as confirmed suitable unless evidence supports that claim.

## 7. Interactive route modification

Allow adding/removing stops from the map or results, reordering them, suggesting order by position along the original route, selecting a bathing facility as the final intermediate stop, recalculating and resetting. Do not automatically add every discovered place.

Typically split a modified route into running from start through discoveries to the bath and walking from the bath to the final destination. Use separate pace settings. Without a bath, support running directly to the destination.

Show original/modified routes with distinct styles and report original distance, modified distance, additional distance, running distance/time, final walking distance/time and total travel time excluding stop duration unless explicitly entered. Make comparing alternative bathing facilities easy. Preserve a valid previous route when recalculation fails and indicate stale results where applicable.

## 8. Suggested routes and detour budgets

Optionally suggest a small number of interesting stops within a user-selected additional distance (500 m, 1 km, 2 km, 20% or custom). Prioritise category relevance, proximity, diversity, user preferences, minimal extra distance and suitable bathing facilities. Use a straightforward bounded heuristic, not a complex optimisation framework. Validate combined detours using Valhalla against the original route; never silently exceed the budget. Explain when no feasible suggestion is available.

## 9. Interface and workflow

Follow `DESIGN.md`. Use a polished, compact, mobile-first, map-centric interface. Consider a desktop map/sidebar and mobile map with collapsible panels or simple bottom sheet.

Primary workflow: select endpoints → calculate route → discover places → select stops → find/select bathing facility → recalculate and compare → export/navigate.

Include route summary, category selection, advanced settings, categorised results, dedicated bathing results, selected waypoints, loading/error states and clear recalculation controls. Map should show endpoints, baseline and modified routes, distinct category markers, highlighted selected waypoints, optional corridor overlay, clustering when needed, linked list/marker interactions and fit-to-route controls. Use an appropriate tile provider with attribution and usage compliance. Support dark mode if natural to the styling system. Avoid complex frontend state management and excessive scrolling.

## 10. Filters and presets

Presets: Scenic run; Shrines and temples; Parks and rivers; Hidden gems; Food and coffee; Vegan food; Rock and alternative culture; Practical facilities; Showers and bathing. Support custom text search where providers allow it.

For rated results where permitted, support minimum/maximum rating, minimum/maximum review count, raw/weighted rating, distance from route, position along route and distance from destination. Optional weighted rating:

```text
weighted_rating = (rating * review_count + prior_rating * prior_weight) / (review_count + prior_weight)
```

Suggested configurable prior: rating 4.0, weight 50. Clearly label this heuristic separately from provider ratings. Review counts do not guarantee reliability. Unrated OSM discoveries should not be automatically treated as inferior. Vegetarian availability or a vegan text match is not proof of vegan food.

## 11. Navigation and export

Support GPX export of Valhalla-generated route geometry and permitted selected waypoints, compatible with common running/navigation apps. Provide a mobile-friendly itinerary, available turn-by-turn instructions, appropriate external navigation links and optionally a current-position marker with browser permission. Full live GPS navigation is not required. Do not include restricted provider content in exported files unless explicitly permitted; check derived-route restrictions too.

## 12. API efficiency and reliability

- Use configurable timeouts, limited retries for transient errors, rate-limit handling, clear errors and bounded per-operation request budgets (including pagination and retries).
- Limit maximum route length and corridor width; deduplicate discoveries and handle partial provider failures gracefully.
- Default to synchronous Requests; use bounded concurrency only where it materially helps and is permitted.
- Discovery is explicitly initiated. Do not issue new discovery requests on every map interaction, filter change or waypoint edit. Recalculate routing independently of discovery.
- Filter/sort already retrieved data locally where permitted. Avoid persistent restricted content, speculative caching infrastructure, Redis and background jobs.
- Show useful request-count and coverage diagnostics, including truncation or budget exhaustion. Never silently present partial results as complete.

## 13. Licensing and provider compliance

Check current documentation and policies before implementation. In particular: Google Maps Platform EEA terms (assuming Swedish billing), Places permitted uses, non-Google map display, combining with external routing, derived calculations, storage, attribution and exports; OSM attribution and ODbL; Overpass, geocoding, map tiles and hosted Valhalla usage policies.

Private, authenticated, non-commercial use does not exempt the application from provider restrictions. OpenStreetMap is the primary discovery source. Google integration must be independently configurable and disabled if the intended use is not clearly permitted. Investigate Places UI Kit or other compliant alternatives rather than circumventing restrictions. The application must remain useful without Google. Do not build a local business directory or persist restricted third-party content.

## 14. Configuration, deployment and security

Provide Dockerfile, compose.yaml, .env.example, README, production Gunicorn configuration and a health endpoint. Deploy behind an HTTPS reverse proxy providing HTTP Basic Authentication; no separate user-management system is needed. Keep secrets server-side, validate inputs, limit requests, implement appropriate CSRF protections, render untrusted data safely and avoid logging API keys or precise personal locations. Do not commit credentials or personal configuration. Only use persistence for concrete needs such as saved locations/preferences; SQLite is sufficient if needed.

Suggested configuration variables:

```text
SUITE_NAME
DEFAULT_START_ADDRESS
VALHALLA_BASE_URL
OVERPASS_BASE_URL
GEOCODING_PROVIDER
GEOCODING_BASE_URL
GOOGLE_MAPS_API_KEY
ENABLE_GOOGLE_PLACES
DEFAULT_CORRIDOR_METRES
DEFAULT_BATH_SEARCH_RADIUS_METRES
DEFAULT_RUNNING_PACE
DEFAULT_WALKING_PACE
MAX_ROUTE_DISTANCE_KM
MAX_API_REQUESTS_PER_SEARCH
```

Document map tile configuration and permitted Valhalla hosting options, including optional regional self-hosting. Do not require self-hosting for initial development or assume public demo servers are suitable for unrestricted usage.

## 15. Testing and acceptance

Mock external APIs; never perform live billable calls in automated tests. Test geometry decoding, coordinate ordering/precision, segment distances, cumulative distance, corridor sampling/filtering, deduplication, rating/review filtering, waypoint order, detour budgets, running/walking estimates, request budgets, input validation, provider errors and partial failures. Include a multi-leg route test and a complete mocked workflow from location selection to route discovery, bath selection and recalculation. Verify mobile layout and reduced-motion behaviour. Prioritise meaningful behaviour over trivial implementation details.

## 16. Implementation process

Review current provider capabilities and policies, identify material uncertainties, then create `IMPLEMENTATION.md` with a concise checklist and significant decisions. Proceed incrementally rather than stopping at the plan.

1. Core routing: location selection, Flask, Valhalla, Leaflet, distance/pace estimates; establish visual tokens early.
2. Discovery: Overpass, route-corridor calculations, categories, markers and filters.
3. Bathing facilities: destination search, suitability evidence, facility selection, run/walk segments.
4. Interactive exploration: waypoint ordering, comparison, detour suggestions, GPX export.
5. Refinement: optional compliant providers, mascot polish, mobile usability, efficiency, error handling, deployment documentation and tests.

Keep the checklist accurate. Make reasonable implementation decisions independently, document significant limitations and ask only when genuinely blocked. The result should be an elegant personal travel tool, not an enterprise application or generic fitness tracker.
