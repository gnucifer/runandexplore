"""Optional Chromium journey check. See README for the extra test dependency."""

import os
import sys
import tempfile
from pathlib import Path
from threading import Event, Thread
from unittest.mock import patch
from xml.etree import ElementTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from selenium import webdriver
from selenium.webdriver import ActionChains
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from test_journey import app, overpass, providers, router
from werkzeug.serving import make_server


def main():
    release_search = Event()

    def delayed_overpass(*args, **kwargs):
        assert release_search.wait(10), "Browser did not release the discovery request"
        return overpass(*args, **kwargs)

    with (
        tempfile.TemporaryDirectory() as tmp,
        patch.dict(
            os.environ,
            SUITE_NAME="Tokyo & 京都",
            VALHALLA_BASE_URL="https://route.test",
            TILE_URL="/static/miso.svg?tile={x}-{y}-{z}",
        ),
        patch("journal.routing.fetch", side_effect=router) as routing,
        patch("journal.discovery.fetch", side_effect=delayed_overpass) as discovery,
    ):
        server = make_server("127.0.0.1", 0, app, threaded=True)
        Thread(target=server.serve_forever, daemon=True).start()
        options = webdriver.ChromeOptions()
        for arg in [
            "--headless",
            "--no-sandbox",
            "--disable-dev-shm-usage",
            "--disable-background-networking",
            "--no-proxy-server",
            "--force-prefers-reduced-motion",
            "--user-data-dir=" + tmp + "/profile",
        ]:
            options.add_argument(arg)
        options.add_experimental_option("prefs", {"download.default_directory": tmp})
        with webdriver.Chrome(
            service=Service("/usr/bin/chromedriver"), options=options
        ) as browser:
            wait = WebDriverWait(browser, 8)
            get = lambda id: browser.find_element("id", id)

            def click(id):
                wait.until(
                    lambda _: (
                        not browser.execute_script(
                            "return !!document.querySelector('[inert]#editor')"
                        )
                    )
                )
                get(id).click()

            def status(text):
                wait.until(lambda _: text in get("status").text)

            browser.get("http://127.0.0.1:" + str(server.server_port))
            assert browser.title == "Run & Explore · Tokyo & 京都"
            assert get("suiteName").text == "Tokyo & 京都"
            for w, h in [(1280, 920), (390, 844)]:
                browser.execute_cdp_cmd(
                    "Emulation.setDeviceMetricsOverride",
                    {
                        "width": w,
                        "height": h,
                        "deviceScaleFactor": 1,
                        "mobile": w < 500,
                    },
                )
                assert browser.execute_script(
                    "return document.documentElement.scrollWidth <= window.innerWidth"
                )
                assert get("map").size["height"] >= 210
            get("mascot").click()
            assert (
                browser.execute_script(
                    "return getComputedStyle(document.querySelector('#mascot img')).animationName"
                )
                == "none"
            )
            for id, offset in [("start", -35), ("end", 35)]:
                picker = browser.find_element("css selector", f'[data-pick="{id}"]')
                picker.click()
                assert get("pickBar").is_displayed()
                ActionChains(browser).move_to_element_with_offset(get("map"), offset, 0).click().perform()
                assert "," in get(id).get_attribute("value")
                assert not get("pickBar").is_displayed()
            chosen_end = get("end").get_attribute("value")
            picker.click()
            click("cancelPick")
            assert chosen_end == get("end").get_attribute("value")
            click("plan")
            status("Route planned")
            get("start").clear()
            get("end").clear()
            get("start").send_keys("35,139")
            get("end").send_keys("35,139.02")
            click("plan")
            status("Route planned")
            discovery.side_effect = providers.Unavailable("Provider temporarily unavailable (HTTP 502).")
            click("discover")
            status("Discovery unavailable")
            assert "failed" in get("places").text and "failed" in get("baths").text
            assert "HTTP 502" in get("coverage").text
            discovery.side_effect = delayed_overpass
            click("discover")
            try:
                assert not get("discover").is_enabled()
                assert get("discover").get_attribute("aria-busy") == "true"
                assert "Searching" in get("discover").text
                assert not browser.execute_script("return document.getElementById('map').inert")
                assert browser.execute_script(
                    "return getComputedStyle(document.querySelector('#discover .search-icon')).animationName"
                ) == "none"
            finally:
                release_search.set()
            status("Search finished")
            assert get("discover").is_enabled()
            assert "Find places & baths" in get("discover").text
            browser.execute_script("document.getElementById('radius').value = '0'")
            click("discover")
            wait.until(lambda _: "Search failed" in get("coverage").text)
            assert get("discover").is_enabled()
            assert get("discover").get_attribute("aria-busy") is None
            browser.execute_script("document.getElementById('radius').value = '1000'")

            get("baths").find_element(
                "xpath", ".//button[text()='Choose bath']"
            ).click()
            click("recalc")
            status("Itinerary updated")
            assert "Walk 0.09 km" in get("comparison").text
            get("places").find_element("xpath", ".//button[text()='Add stop']").click()
            assert not get("export").is_enabled()
            routing.side_effect = lambda *a, **kw: {"trip": {"legs": []}}
            click("recalc")
            status("last calculated route")
            routing.side_effect = router
            click("recalc")
            status("Itinerary updated")
            click("export")
            gpx = Path(tmp) / "run-and-explore.gpx"
            wait.until(lambda _: gpx.exists())
            root = ElementTree.parse(gpx).getroot()
            assert root.get("creator") == root.findtext(".//{*}trk/{*}name") == "Run & Explore"
            assert len(root.findall(".//{*}trkpt")) == 4
            assert [n.text for n in root.findall(".//{*}wpt/{*}name")] == [
                "Hill shrine",
                "Steam & Pine",
            ]
            click("reset")
            get("suggest").find_element("xpath", "ancestor::details/summary").click()
            from selenium.webdriver.support.ui import Select

            Select(get("budget")).select_by_value("custom")
            get("customBudget").clear()
            get("customBudget").send_keys("0")
            click("suggest")
            status("exceeds your budget")
            assert not get("suggestion").text
            Select(get("budget")).select_by_value("1")
            click("suggest")
            status("Suggestion checked")
            get("suggestion").find_element("tag name", "button").click()
            assert "Hill shrine" in get("stops").text
        server.shutdown()
    print(
        "Mobile journey, reduced motion, failure recovery, suggestion and GPX passed."
    )


if __name__ == "__main__":
    main()
