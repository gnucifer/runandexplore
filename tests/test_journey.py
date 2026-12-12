import os
import unittest
from itertools import pairwise
from unittest.mock import Mock, patch

from app import app
from journal import geo, providers

A = [35.0, 139.0]
B = [35.0, 139.02]
STOP = [35.00005, 139.008]
BATH = [35.0002, 139.019]


def encode(line):
    out = []
    prev = [0, 0]
    for p in line:
        for i, degrees in enumerate(p):
            n = round(degrees * 1e6)
            delta = n - prev[i]
            prev[i] = n
            bits = ~(delta << 1) if delta < 0 else delta << 1
            while bits >= 32:
                out.append(chr(((bits & 31) | 32) + 63))
                bits >>= 5
            out.append(chr(bits + 63))
    return "".join(out)


def router(url, json):
    assert json["costing"] == "pedestrian"
    points = [[p["lat"], p["lon"]] for p in json["locations"]]
    legs = [
        {
            "shape": encode([a, b]),
            "summary": {"length": geo.distance(a, b) / 1000},
            "maneuvers": [{"instruction": "Follow the footpath"}],
            "elevation": [12, 15],
        }
        for a, b in pairwise(points)
    ]
    return {"trip": {"legs": legs}}


def overpass(url, data):
    if "public_bath" in data["data"]:
        item = {
            "type": "way",
            "id": 2,
            "center": {"lat": BATH[0], "lon": BATH[1]},
            "tags": {"amenity": "public_bath", "name": "Steam & Pine"},
        }
    else:
        item = {
            "type": "node",
            "id": 1,
            "lat": STOP[0],
            "lon": STOP[1],
            "tags": {"religion": "shinto", "name": "Hill shrine"},
        }
    return {"elements": [item, item]}


class Journey(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        self.enterContext(
            patch.dict(os.environ, VALHALLA_BASE_URL="https://route.test")
        )
        self.route = self.enterContext(
            patch("journal.routing.fetch", side_effect=router)
        )
        self.search = self.enterContext(
            patch("journal.discovery.fetch", side_effect=overpass)
        )

    def post(self, path, **body):
        return self.client.post("/api/" + path, json=body, headers={"X-Journal": "1"})

    def test_journey(self):
        with patch(
            "journal.providers.fetch",
            return_value=[{"display_name": "Station", "lat": "35", "lon": "139"}],
        ):
            start = self.post("search", query="Station").json["matches"][0]["point"]
        r = self.post("route", points=[start, B], run=6, walk=12).json["routes"][0]
        self.assertEqual(r["line"], [A, B])
        data = self.post(
            "discover",
            line=r["line"],
            end=B,
            categories=["Shrines"],
            width=300,
            radius=1000,
        ).json
        self.assertEqual(
            (len(data["places"]), len(data["baths"]), data["requests"]), (1, 1, 2)
        )
        place, bath = data["places"][0], data["baths"][0]
        self.assertTrue(bath["center"])
        self.assertEqual(bath["evidence"]["Day visitors"], "Unknown")
        self.assertAlmostEqual(place["offset"], 6, delta=1)
        ordered = [start, place["point"], bath["point"], B]
        mod = self.post("route", points=ordered, bath=True, run=6, walk=12).json[
            "routes"
        ][0]
        self.assertEqual(mod["line"], ordered)
        self.assertEqual(mod["split"], 2)
        self.assertAlmostEqual(mod["walk_minutes"], geo.distance(BATH, B) / 1000 * 12)
        self.assertAlmostEqual(mod["run_minutes"], mod["run"] * 6)
        self.assertEqual(mod["elevation"], [12, 15])

    def test_limits_and_partial_results(self):
        args = {
            "line": [A, B],
            "end": B,
            "categories": ["Shrines"],
            "width": 300,
            "radius": 1000,
        }
        self.search.side_effect = [
            providers.Unavailable("Overpass busy"),
            overpass("", {"data": "public_bath"}),
        ]
        data = self.post("discover", **args).json
        self.assertEqual(data["status"], {"places": "failed", "baths": "complete"})
        self.assertTrue(data["baths"])
        self.assertTrue(data["warnings"])
        self.search.side_effect = lambda *a, **kw: {"elements": [], "remark": "Timeout"}
        with patch.dict(os.environ, MAX_API_REQUESTS_PER_SEARCH="1"):
            data = self.post("discover", **args).json
            self.assertEqual(data["status"], {"places": "partial", "baths": "skipped"})
            self.assertEqual(data["requests"], 1)
            self.assertEqual(len(data["warnings"]), 2)
        self.assertEqual(
            self.post("discover", **(args | {"width": 1001})).status_code, 400
        )

    def test_corridor_filters_centres_and_reports_cap(self):
        near = overpass("", {"data": ""})["elements"][0]
        outside = near | {"id": 3, "lat": 35.01}
        self.search.side_effect = lambda *a, **kw: {
            "elements": [outside, near] + [near] * 159
        }
        data = self.post(
            "discover",
            line=[A, B],
            end=B,
            categories=["Shrines"],
            width=100,
            radius=100,
        ).json
        self.assertEqual([p["id"] for p in data["places"]], ["node/1"])
        self.assertIn("capped", data["warnings"][0])

    def test_bath_search_filters_rectangle_corners(self):
        def reply(url, data):
            self.assertNotIn("around:", data["data"])
            return {"elements": [
                {"type": "node", "id": i, "lat": lat, "lon": lon,
                 "tags": {"amenity": "shower"}}
                for i, (lat, lon) in enumerate([(35.008,139.029), B])
            ]}
        self.search.side_effect = reply
        data = self.post("discover", line=[A,B], end=B, categories=[], width=300, radius=1000).json
        self.assertEqual([p["id"] for p in data["baths"]], ["node/1"])

    def test_validation(self):
        for pts in [[], [A, [91, 0]], [A, [True, 10]], [A, [36, 140]]]:
            self.assertEqual(
                self.post("route", points=pts, run=6, walk=12).status_code, 400
            )
        self.route.assert_not_called()
        self.assertEqual(self.client.post("/api/route", json={}).status_code, 403)
        self.route.side_effect = lambda *a, **kw: {"trip": {"legs": []}}
        self.assertEqual(
            self.post("route", points=[A, B], run=6, walk=12).status_code, 503
        )

    def test_geo(self):
        line = [(0, 0), (0, 0), (0, 0.01), (0, 0)]
        off, along = geo.locate((0.001, 0.005), line)
        self.assertAlmostEqual(off, 111.2, delta=0.1)
        self.assertAlmostEqual(along, 556, delta=0.2)
        self.assertLess(geo.distance((0, 179.999), (0, -179.999)), 224)
        dense = [(35 + i / 1e5, 139 + i / 1e5) for i in range(100)]
        simplified = geo.query_line(dense)
        self.assertLess(len(simplified), len(dense))
        self.assertEqual(simplified[-1], dense[-1])
        self.assertTrue(all(geo.locate(p, simplified)[0] <= 45 for p in dense))
        self.assertEqual(geo.decode("_izlhA~rlgdF"), [(38.5, -120.2)])

    def test_overloaded_discovery(self):
        with patch("journal.providers.requests.request", return_value=Mock(status_code=502)):
            self.search.side_effect = lambda *a, **kw: providers.fetch("https://overload.test", **kw)
            data = self.post("discover", line=[A, B], end=B, categories=["Shrines"],
                             width=500, radius=1000).json
        self.assertEqual(data["status"], {"places": "failed", "baths": "failed"})
        self.assertTrue(all("HTTP 502" in note for note in data["warnings"]))

    def test_rate_limit(self):
        response = Mock(status_code=429, headers={"Retry-After": "60"})
        with patch("journal.providers.requests.request", return_value=response) as req:
            for _ in range(2):
                with self.assertRaises(providers.Unavailable):
                    providers.fetch("https://cooldown.test")
            self.assertEqual(req.call_count, 1)
