import os
import re

from flask import Flask, abort, jsonify, render_template, request
from werkzeug.exceptions import HTTPException

from journal import discovery, geo, providers, routing

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024
env = os.environ.get
LIMIT = float(env("MAX_ROUTE_DISTANCE_KM", 35))


@app.get("/")
def index():
    return render_template(
        "index.html",
        presets=discovery.PRESETS,
        categories=discovery.TAGS,
        profiles=routing.PRESETS,
        suite_name=env("SUITE_NAME", "").strip() or "Tatianas and Davids's Japan Adventure",
        address=env("DEFAULT_START_ADDRESS", ""),
        corridor=int(env("DEFAULT_CORRIDOR_METRES", 300)),
        radius=int(env("DEFAULT_BATH_SEARCH_RADIUS_METRES", 1000)),
        run=env("DEFAULT_RUNNING_PACE", 6),
        walk=env("DEFAULT_WALKING_PACE", 12),
        tiles=env("TILE_URL", "https://tile.openstreetmap.org/{z}/{x}/{y}.png"),
        credit=env("TILE_CREDIT", ""),
    )


@app.get("/health")
def health():
    return {"status": "ok"}


@app.before_request
def guard():
    if request.method == "POST":
        # Cross-origin scripts cannot set this header without a CORS preflight.
        if request.headers.get("X-Journal") != "1" or not request.is_json:
            abort(403)
        if not isinstance(request.get_json(), dict):
            raise ValueError("Expected a JSON object.")


@app.after_request
def headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["X-Frame-Options"] = "DENY"
    if request.path.startswith("/api"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.errorhandler(ValueError)
@app.errorhandler(providers.Unavailable)
@app.errorhandler(HTTPException)
def error(exc):
    status = (
        exc.code
        if isinstance(exc, HTTPException)
        else 503
        if isinstance(exc, providers.Unavailable)
        else 400
    )
    return jsonify(error=str(exc)), status


def number(data, key, low, high):
    n = data.get(key)
    if type(n) not in (int, float) or not low <= n <= high:
        raise ValueError(f"{key} must be between {low} and {high}.")
    return n


def points(data, key, maximum):
    values = data.get(key)
    if not isinstance(values, list) or not 2 <= len(values) <= maximum:
        raise ValueError("Choose a supported number of locations.")
    return [geo.point(p) for p in values]


@app.post("/api/search")
def addresses():
    query = request.json.get("query")
    if not isinstance(query, str) or not 2 <= len(query.strip()) <= 180:
        raise ValueError("Enter a place name between 2 and 180 characters.")
    return jsonify(
        matches=providers.geocode(
            env("GEOCODING_BASE_URL", "https://nominatim.openstreetmap.org/search"),
            query.strip(),
        )
    )


@app.post("/api/route")
def calculate():
    data = request.json
    locs = points(data, "points", 12)
    preset = data.get("preset", "Direct")
    if preset not in list(routing.PRESETS):
        raise ValueError("Unknown route style.")
    bath = data.get("bath", False)
    if not isinstance(bath, bool) or bath and len(locs) < 3:
        raise ValueError("Choose a bath before splitting the journey.")
    url = env("VALHALLA_BASE_URL")
    if not url:
        raise providers.Unavailable(
            "Set VALHALLA_BASE_URL to your routing service before planning."
        )
    return jsonify(
        routes=routing.route(
            url,
            locs,
            preset,
            bath,
            number(data, "run", 1, 40),
            number(data, "walk", 1, 60),
            LIMIT,
            data.get("alternatives") is True,
        )
    )


@app.post("/api/discover")
def discover():
    data = request.json
    line = points(data, "line", 12000)
    if geo.length(line) > LIMIT * 1020:
        raise ValueError("Route exceeds the search limit.")
    end = geo.point(data.get("end"))
    if geo.distance(end, line[-1]) > 5000:
        raise ValueError("Destination is too far from the routed path.")
    cats = data.get("categories")
    if (
        not isinstance(cats, list)
        or any(c not in list(discovery.TAGS) for c in cats)
        or len(cats) > len(discovery.TAGS)
    ):
        raise ValueError("Unknown discovery categories.")
    width = number(data, "width", 100, 1000)
    radius = number(data, "radius", 100, 3000)
    term = (
        data.get("term", "").strip() if isinstance(data.get("term", ""), str) else None
    )
    if term is None or not re.fullmatch(r"[\w -]{0,40}", term):
        raise ValueError("Use up to 40 letters, numbers, spaces or hyphens for a name.")
    result = {"places": [], "baths": [], "warnings": [], "requests": 0}
    result["status"] = {"places": "skipped", "baths": "skipped"}
    for key, groups, metres in [
        ("places", cats, width),
        ("baths", [discovery.BATH], radius),
    ]:
        if key == "places" and not groups and not term:
            continue
        if result["requests"] >= int(env("MAX_API_REQUESTS_PER_SEARCH", 2)):
            result["warnings"].append(f"Request budget reached before searching {key}.")
            break
        result["requests"] += 1
        try:
            result[key], notes = discovery.search(
                env("OVERPASS_BASE_URL", "https://overpass-api.de/api/interpreter"),
                line,
                end,
                groups,
                metres,
                key == "baths",
                term if key == "places" else "",
            )
            result["status"][key] = "partial" if notes else "complete"
            result["warnings"].extend(f"{key.capitalize()}: {note}" for note in notes)
        except providers.Unavailable as exc:
            result["status"][key] = "failed"
            result["warnings"].append(f"{key.capitalize()}: {exc}")
    return jsonify(result)
