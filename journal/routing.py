from math import isfinite

from . import geo
from .providers import Unavailable, fetch

PRESETS = {
    "Direct": {},
    "Pleasant running route": {"walkway_factor": 0.8, "sidewalk_factor": 0.85},
    "Avoid hills and stairs": {"use_hills": 0, "step_penalty": 180},
}


def route(url, points, preset, bath, run_pace, walk_pace, limit, alternatives=False):
    if geo.length(points) > limit * 1000:
        raise ValueError("Waypoints exceed the configured route limit.")
    payload = {
        "locations": [{"lat": a, "lon": b, "type": "break"} for a, b in points],
        "costing": "pedestrian",
        "costing_options": {"pedestrian": PRESETS[preset]},
        "units": "kilometers",
        "shape_format": "polyline6",
        "elevation_interval": 100,
        "alternates": int(alternatives and len(points) == 2),
    }
    data = fetch(url.rstrip("/") + "/route", json=payload)

    def unpack(trip):
        line, instructions, snaps, elevations = [], [], [], []
        walk, total, split = 0, 0, 0
        legs = trip["legs"]
        if len(legs) != len(points) - 1:
            raise ValueError
        for i, leg in enumerate(legs):
            path = geo.decode(leg["shape"])
            if len(path) < 2:
                raise ValueError
            snaps.append(round(geo.distance(points[i], path[0])))
            if i == len(legs) - 1:
                snaps.append(round(geo.distance(points[-1], path[-1])))
            km = float(leg["summary"]["length"])
            if not isfinite(km) or km < 0:
                raise ValueError
            total += km
            if line and line[-1] == path[0]:
                line.extend(path[1:])
            else:
                line.extend(path)
            if bath and i == len(legs) - 1:
                walk, split = km, len(line) - len(path)
            instructions.extend(
                m["instruction"]
                for m in leg.get("maneuvers", [])
                if m.get("instruction")
            )
            elevations.extend(
                x
                for x in leg.get("elevation", [])
                if isinstance(x, (int, float)) and x > -1000
            )
        return {
            "line": line,
            "km": total,
            "run": total - walk,
            "walk": walk,
            "split": split,
            "run_minutes": (total - walk) * run_pace,
            "walk_minutes": walk * walk_pace,
            "directions": instructions,
            "snaps": snaps,
            "elevation": [min(elevations), max(elevations)] if elevations else None,
        }

    try:
        routes = [unpack(data["trip"])] + [
            unpack(a["trip"]) for a in data.get("alternates", [])
        ]
    except (AttributeError, IndexError, KeyError, TypeError, ValueError):
        raise Unavailable("Routing provider returned an incomplete route.") from None
    if routes[0]["km"] > limit or len(routes[0]["line"]) > 12000:
        raise ValueError("Routed journey exceeds the supported route length or detail.")
    return [r for r in routes if r["km"] <= limit and len(r["line"]) <= 12000]
