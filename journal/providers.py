"""Shared low-volume provider transport for the single-worker deployment."""

import os
from collections import defaultdict
from functools import lru_cache
from threading import Lock
from time import monotonic, sleep

import requests

from .geo import point


class Unavailable(Exception):
    pass


_lock = Lock()
_next = defaultdict(float)


def fetch(url, **kwargs):
    with _lock:
        delay = _next[url] - monotonic()
        if delay > 1.11:
            raise Unavailable("Provider is cooling down. Please try again shortly.")
        if delay > 0:
            sleep(delay)
        _next[url] = monotonic() + 1.1
    identity = os.getenv("PROVIDER_ID", "RunAndExplore/1.0")
    try:
        r = requests.request(
            "POST" if "json" in kwargs or "data" in kwargs else "GET",
            url,
            headers={"User-Agent": identity, "X-Client-Id": identity},
            timeout=(4, float(os.getenv("API_TIMEOUT_SECONDS", "24"))),
            allow_redirects=False,
            **kwargs,
        )
        if r.status_code == 429:
            wait = r.headers.get("Retry-After", "")
            with _lock:
                _next[url] = monotonic() + (
                    min(int(wait), 86400) if wait.isdecimal() else 60
                )
            raise Unavailable("Provider rate limit reached. Try again later.")
        if r.status_code in (400, 442) and "json" in kwargs:
            raise Unavailable(
                "No connected pedestrian route found. Try points closer to a street."
            )
        if r.status_code in (502, 503, 504):
            raise Unavailable(
                f"Provider temporarily unavailable (HTTP {r.status_code}). Try again later."
            )
        if not 200 <= r.status_code < 300:
            raise Unavailable(f"Provider rejected the request (HTTP {r.status_code}).")
        return r.json()
    except requests.Timeout:
        raise Unavailable("Provider request timed out. Try again later.") from None
    except requests.ConnectionError:
        raise Unavailable("Could not connect to the configured provider.") from None
    except ValueError:
        raise Unavailable("Provider returned an unreadable response.") from None
    except requests.RequestException:
        raise Unavailable(
            "The map provider could not complete this request. Try again later."
        ) from None


@lru_cache(maxsize=128)
def geocode(url, query):
    data = fetch(url, params={"format": "jsonv2", "q": query, "limit": 5})
    try:
        return [
            {
                "name": r["display_name"],
                "point": point([float(r["lat"]), float(r["lon"])]),
            }
            for r in data
        ]
    except (KeyError, TypeError, ValueError):
        raise Unavailable(
            "The address provider returned an unreadable match."
        ) from None
