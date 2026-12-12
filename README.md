# Run & Explore

A private, mobile-friendly running journal for planning a pedestrian route, discovering places along it and choosing somewhere to wash before the final walk.

## Start with Docker

1. Copy the configuration with `cp .env.example .env`. Set `VALHALLA_BASE_URL` to a permitted routing endpoint and `PROVIDER_ID` to an identifying application name and operator contact. Put your accommodation address in `DEFAULT_START_ADDRESS` locally.
2. Run `docker compose up --build -d`. Check `curl --fail http://127.0.0.1:8000/health`. The app and assets use the root URL path.
3. Forward your HTTPS reverse proxy to `127.0.0.1:8000`. Require HTTP Basic Authentication for all paths. Keep coordinates and request bodies out of proxy logs. Browser location access requires HTTPS or localhost.

The example routing endpoint is the low-volume FOSSGIS demonstration service. Review its fair-use rules and maintainer notification request before publishing an application that uses it. For sustained use, choose a hosted service whose terms cover your usage, or build regional Valhalla tiles from a current OSM extract, add elevation data if wanted, and point the app at that Valhalla service. The base URL is the service root, without `/route`. [Valhalla hosting notes](https://github.com/valhalla/valhalla#demo-server) · [Regional tile setup](https://valhalla.github.io/valhalla/building/)

## Plan a journey

Choose both endpoints using search and a matching result, decimal coordinates, a map tap, a saved place or browser location. **Plan route** creates the original route. Choose a preset or individual categories, then **Find places & baths**. The corridor follows the original route. Baths have their own destination radius. Open a bath’s evidence and source before choosing it.

Add places in your preferred order, optionally pick a bath, then **Recalculate**. Everything up to the bath is a run. The final leg is a walk. Compare totals, read the itinerary or download the calculated track as GPX. **Check one suggested stop** evaluates one additional discovery against your chosen extra distance. Accepting a suggestion uses the route already checked. Stop time is excluded.

Saved endpoints stay in this browser’s local storage and can be forgotten individually. Other journey state lasts until you reload. Searching an address sends the text to the configured geocoder. Routing and discovery send coordinates to their respective providers. Tiles are requested directly by the browser.

## Provider configuration and evidence

- **Addresses** use the Nominatim search interface. Set `GEOCODING_BASE_URL` to the complete search endpoint. Lookups require explicit submission. The server caches up to 128 distinct searches in memory and spaces requests by at least 1.1 seconds. Retain the single Gunicorn worker when using the public service. Avoid submitting confidential information to public providers. [Usage policy](https://operations.osmfoundation.org/policies/nominatim/)
- **Routing** uses pedestrian costing, kilometre units and polyline6. Direct uses pedestrian defaults. Pleasant reduces the walkway and sidewalk cost factors. Avoid hills and stairs sets hill preference to zero and adds a stair penalty. Paths may still include hills, stairs, traffic or unpaved surfaces. These presets give no scenic or safety guarantee. Alternatives apply to two endpoints. Elevation depends on the host’s graph. [Routing reference](https://valhalla.github.io/valhalla/api/route/api-reference/)
- **Discovery** uses two bounded Overpass queries per search by default. Set `OVERPASS_BASE_URL` to the interpreter URL. Both queries handle nodes, ways and relations. Ways and relations use representative centres, which can miss nearby entrances or parts of long features. The app filters against the original route and labels centres. It reports result caps, partial responses and failed searches. Fixed category predicates and bath evidence fields are in [discovery.py](journal/discovery.py). Pedestrian streets, specialist shops and music venues are candidates. Retail independence, music genre and day access need verification. [Overpass spatial queries](https://wiki.openstreetmap.org/wiki/Overpass_API/Overpass_QL#Around) · [Public instance limits](https://dev.overpass-api.de/overpass-doc/en/preface/commons.html) · [OSM bath tagging](https://wiki.openstreetmap.org/wiki/Tag:amenity%3Dpublic_bath)
- **Tiles and exports** credit OpenStreetMap contributors. The default HTTPS raster tile layer uses the browser cache and referrer. There is no offline prefetch. Alternative public tile URLs must be safe to expose to browsers. Supply any additional provider attribution in `TILE_CREDIT` and check its required format before switching. Select a routing host that permits GPX export. [Tile policy](https://operations.osmfoundation.org/policies/tiles/) · [OpenStreetMap licensing](https://www.openstreetmap.org/copyright)
- **Google Places** is omitted. For Swedish billing, EEA terms restrict use of most Places content with any map. The UI Kit has specific exceptions, but those do not establish permission to extract its results for Valhalla detours or GPX. Search Along Route documents a Google Routes API polyline. Only OSM-derived results enter this application, so provider ratings and review-count filters are unavailable. [EEA terms §§15–16](https://cloud.google.com/terms/maps-platform/eea/maps-service-terms) · [Search Along Route](https://developers.google.com/maps/documentation/places/web-service/search-along-route)

Timeouts, per-search request limits, maximum journey distance, corridor width, bath radius and paces are configured in [.env.example](.env.example). Keep the corridor default among 100, 250, 300, 500 or 1000 metres, the bath radius between 100 and 3000 metres and paces in minutes per kilometre. Requests use a four-second connection timeout and a configurable read timeout. Rate-limited requests enter cooldown. A retry requires a fresh user action.

## Local development and verification

Python 3.11+ is required for the tests. In a virtual environment:

```sh
pip install -r requirements.txt
python -m unittest discover -s tests -v
VALHALLA_BASE_URL=https://valhalla1.openstreetmap.de flask --app app run
```

Local Flask and Gunicorn read process environment variables. Compose loads the local env file. Run `npm ci && npm run build` after changing the Tailwind/DaisyUI theme or template utility classes. Compiled CSS and Leaflet are included for Python-only deployment.

The optional browser smoke test uses Chromium, matching chromedriver at `/usr/bin/chromedriver` and Selenium (`pip install selenium`). Run `python tests/browser_smoke.py`. It serves local fixture tiles, mocks providers and verifies the mobile itinerary, failed recalculation, GPX, detour budget and reduced motion.
