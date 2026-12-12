"""Coordinates are (latitude, longitude). Distances are metres."""

from itertools import pairwise
from math import cos, hypot, radians

R = 6371008.8


def point(value):
    if not isinstance(value, (tuple, list)) or len(value) != 2:
        raise ValueError("Choose a latitude and longitude.")
    if any(type(n) not in (int, float) for n in value):
        raise ValueError("Coordinates must be finite numbers.")
    lat, lon = value
    if not -90 <= lat <= 90 or not -180 <= lon <= 180:
        raise ValueError("Coordinates are outside the map.")
    return lat, lon


def vector(a, b):
    dx = (b[1] - a[1] + 180) % 360 - 180
    return (R * radians(dx) * cos(radians((a[0] + b[0]) / 2)), R * radians(b[0] - a[0]))


def distance(a, b):
    return hypot(*vector(a, b))


def length(line):
    return sum(distance(a, b) for a, b in pairwise(line))


def locate(p, line):
    best = (float("inf"), 0)
    along = 0
    for a, b in pairwise(line):
        x, y = vector(a, b)
        px, py = vector(a, p)
        size = hypot(x, y)
        t = min(1, max(0, (px * x + py * y) / size**2)) if size else 0
        best = min(best, (hypot(px - t * x, py - t * y), along + t * size))
        along += size
    return best


def query_line(line, tolerance=45):
    # Every omitted vertex is within tolerance of a retained vertex along
    # the original path. Enlarge the provider radius by the same amount.
    retained = [line[0]]
    travelled = 0
    for a, b in pairwise(line):
        travelled += distance(a, b)
        if travelled >= tolerance:
            retained.append(b)
            travelled = 0
    if retained[-1] != line[-1]:
        retained.append(line[-1])
    return retained


def decode(shape):
    coords = [0, 0]
    points = []
    pos = 0
    while pos < len(shape):
        for axis in (0, 1):
            value = shift = 0
            while True:
                byte = ord(shape[pos]) - 63
                pos += 1
                if not 0 <= byte <= 63 or shift > 30:
                    raise ValueError("Invalid route geometry.")
                value |= (byte & 31) << shift
                if byte < 32:
                    break
                shift += 5
            coords[axis] += ~(value >> 1) if value & 1 else value >> 1
        points.append(point([n / 1e6 for n in coords]))
    return points
