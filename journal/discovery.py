"""Fixed tag predicates serve both Overpass queries and local classification."""

import re
from math import cos, degrees, radians

from . import geo
from .providers import Unavailable, fetch

TAGS = {
    "Shrines": [("religion", "shinto")],
    "Temples": [("religion", "buddhist")],
    "Parks & gardens": [("leisure", "park|garden")],
    "Viewpoints": [("tourism", "viewpoint")],
    "Waterfronts": [("waterway", "river|canal|stream"), ("natural", "beach")],
    "Historic sites": [("historic", "castle|ruins|archaeological_site|memorial")],
    "Monuments": [("historic", "monument")],
    "Architecture": [("building:architecture", ".+")],
    "Shopping streets": [("highway", "pedestrian")],
    "Cafés": [("amenity", "cafe")],
    "Restaurants": [("amenity", "restaurant")],
    "Vegan options": [("diet:vegan", "yes|only")],
    "Small shops": [("shop", "craft|books|antiques|boutique")],
    "Record shops": [("shop", "music")],
    "Music venues": [("amenity", "music_venue"), ("club", "music")],
    "Toilets": [("amenity", "toilets")],
    "Drinking water": [("amenity", "drinking_water")],
    "Convenience stores": [("shop", "convenience")],
    "Baths & showers": [
        ("amenity", "public_bath|shower"),
        ("natural", "hot_spring"),
        ("shower", "yes"),
        ("leisure", "fitness_centre|sports_centre"),
        ("name", ".*(ランニングステーション|ランステ|銭湯|日帰り温泉).*"),
    ],
}
BATH = "Baths & showers"
PRESETS = {
    "Scenic run": ["Shrines", "Parks & gardens", "Viewpoints"],
    "Shrines and temples": ["Shrines", "Temples"],
    "Parks and rivers": ["Parks & gardens", "Waterfronts"],
    "Hidden gems": ["Historic sites", "Architecture", "Small shops", "Monuments"],
    "Food and coffee": ["Restaurants", "Cafés"],
    "Vegan food": ["Vegan options"],
    "Rock and alternative culture": ["Record shops", "Music venues"],
    "Practical facilities": ["Toilets", "Drinking water", "Convenience stores"],
    "Showers and bathing": [BATH],
}
FIELDS = {
    "Bath type": "bath:type",
    "Opening hours": "opening_hours",
    "Price": "charge",
    "Fee": "fee",
    "Access": "access",
    "Day visitors": "day_pass",
    "Showers": "shower",
    "Lockers": "lockers",
    "Changing room": "changing_room",
    "Towel rental": "towel:rental",
    "Gender separated": "gender_segregated",
    "Private bath": "private_bath",
    "Tattoos": "tattoo",
}


def search(url, line, end, categories, width, baths=False, term=""):
    path = [end] if baths else geo.query_line(line)
    coords = ",".join(f"{n:.6f}" for p in path for n in p)
    area = f"(around:{width if baths else width + 46},{coords})"
    if baths:
        # Overpass can use its spatial index for a small rectangle. The final
        # distance check below still enforces the requested circular radius.
        lat, lon = end
        pad = degrees((width + 1) / geo.R)
        if abs(lat) + pad < 90:
            lon_pad = pad / cos(radians(abs(lat) + pad))
            if abs(lon) + lon_pad < 180:
                area = f"({lat-pad:.6f},{lon-lon_pad:.6f},{lat+pad:.6f},{lon+lon_pad:.6f})"
    rules = [
        f'nwr["{key}"="{pattern}"]{area};' if re.fullmatch(r"[a-z_]+", pattern)
        else f'nwr["{key}"~"^({pattern})$"]{area};'
        for cat in categories
        for key, pattern in TAGS[cat]
    ]
    if term:
        # Only letters, spaces and digits are accepted by the HTTP boundary.
        rules.append(f'nwr["name"~"{term}",i]{area};')
    query = "[out:json][timeout:18];(" + "".join(rules) + ");out center 161;"
    data = fetch(url, data={"data": query})
    if not isinstance(data, dict) or not isinstance(data.get("elements"), list):
        raise Unavailable("Overpass returned unreadable results.")
    results, seen = [], set()
    for item in data["elements"][:160]:
        try:
            tags = item.get("tags", {})
            center = item.get("center", item)
            p = geo.point([center["lat"], center["lon"]])
            key = f"{item['type']}/{int(item['id'])}"
        except (AttributeError, KeyError, TypeError, ValueError):
            continue
        if not isinstance(tags, dict) or not all(
            isinstance(v, str) for v in tags.values()
        ):
            continue
        if key in seen or item["type"] not in ("node", "way", "relation"):
            continue
        seen.add(key)
        matched = [
            cat
            for cat in categories
            if any(re.fullmatch(pattern, tags.get(k, "")) for k, pattern in TAGS[cat])
        ]
        if not matched and not (
            term and term.casefold() in tags.get("name", "").casefold()
        ):
            continue
        offset, along = geo.locate(p, line)
        dest = geo.distance(end, p)
        if (dest if baths else offset) > width:
            continue
        evidence = (
            {name: tags.get(k, "Unknown") for name, k in FIELDS.items()}
            if baths
            else {}
        )
        if baths and tags.get("amenity") == "shower":
            evidence["Showers"] = "Mapped shower facility"
        results.append(
            {
                "id": key,
                "point": p,
                "name": tags.get("name")
                or tags.get("name:en")
                or f"Unnamed {(matched or ['place'])[0].lower()}",
                "categories": matched or ["Name match"],
                "offset": round(offset),
                "along": round(along),
                "dest": round(dest),
                "center": item["type"] != "node",
                "evidence": evidence,
                "website": tags.get("website") or tags.get("contact:website"),
                "kind": tags.get("amenity")
                or tags.get("leisure")
                or tags.get("natural")
                or "name match",
            }
        )
    warnings = []
    if len(data["elements"]) > 160:
        warnings.append(
            "Search capped at 160 map features. Narrow your categories for more coverage."
        )
    if data.get("remark"):
        warnings.append("Overpass reported partial coverage.")
    return sorted(results, key=lambda p: p["dest" if baths else "along"]), warnings
