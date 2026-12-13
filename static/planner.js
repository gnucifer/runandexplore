import { $, element as el, button } from "./dom.js";
import { map, drawMap } from "./map.js";
function link(label, url) {
  const a = el("a", label);
  a.href = url;
  a.target = "_blank";
  a.rel = "noopener noreferrer";
  return a;
}
function say(text, error = false) {
  $("status").textContent = text;
  $("status").classList.toggle("error", error);
}
async function api(path, body) {
  const r = await fetch("/api/" + path, {
    method: "POST",
    headers: { "Content-Type": "application/json", "X-Journal": "1" },
    body: JSON.stringify(body),
  });
  const data = await r.json();
  if (!r.ok) throw Error(data.error || "Request failed.");
  return data;
}
let busy = false;
async function task(message, action, { allowMap = false } = {}) {
  if (busy) return;
  setPicker(null);
  busy = true;
  const regions = [$("editor"), $("journey")];
  if (!allowMap) regions.push($("map"));
  regions.forEach((n) => (n.inert = true));
  say(message);
  try {
    await action();
  } catch (e) {
    say(e.message + (base ? " Your last calculated route is still on the map." : ""), true);
  } finally {
    busy = false;
    regions.forEach((n) => (n.inert = false));
  }
}
const presets = JSON.parse($("preset-data").textContent);
const endpoints = { start: null, end: null };
let base = null,
  modified = null,
  appliedStops = [],
  stops = [],
  bath = null;
let found = { places: [], baths: [] },
  picking = null,
  staleBase = false,
  dirty = false;
let saved = [];
try {
  const stored = JSON.parse(localStorage.getItem("explore-saved") || "[]");
  if (Array.isArray(stored))
    saved = stored.filter(
      (item) =>
        typeof item?.name === "string" &&
        Array.isArray(item.point) &&
        item.point.length === 2 &&
        item.point.every(Number.isFinite),
    );
} catch {}
function markBase() {
  $("suggestion").replaceChildren();
  if (base) {
    staleBase = true;
    say("Journey settings changed. Plan again to update your original route.");
  }
  syncButtons();
}
function coords(text) {
  const match = text.trim().match(/^([-+]?\d+(?:\.\d+)?)\s*,\s*([-+]?\d+(?:\.\d+)?)$/);
  if (!match) return null;
  const p = match.slice(1).map(Number);
  if (Math.abs(p[0]) > 90 || Math.abs(p[1]) > 180) throw Error("Coordinates are outside the map.");
  return p;
}
function setEnd(id, item) {
  endpoints[id] = item;
  $(id).value = item.name;
  $(id + "Matches").replaceChildren();
  setPicker(null);
  markBase();
  draw();
  map.setView(item.point, 15);
}
function geoItem(p) {
  return { point: p, name: p.map((n) => n.toFixed(5)).join(", ") };
}
function endpoint(id) {
  if (endpoints[id]) return endpoints[id];
  const p = coords($(id).value);
  if (p) return geoItem(p);
  throw Error(
    "Search and choose a match for the " + (id === "start" ? "starting point" : "destination") + ".",
  );
}
function search(id) {
  task("Looking up places…", async () => {
    const p = coords($(id).value);
    if (p) {
      setEnd(id, geoItem(p));
      say("Coordinates selected.");
      return;
    }
    const { matches } = await api("search", { query: $(id).value });
    $(id + "Matches").replaceChildren(
      ...matches.map((item) =>
        button(item.name, () => {
          setEnd(id, item);
          say("Place selected.");
        }),
      ),
    );
    say(
      matches.length ? "Choose a matching place." : "No matches. Try a nearby landmark or pick on the map.",
    );
  });
}
for (const id of ["start", "end"]) {
  $(id).oninput = () => {
    endpoints[id] = null;
    $(id + "Matches").replaceChildren();
    markBase();
    draw();
  };
  $(id).onkeydown = (e) => {
    if (e.key === "Enter") search(id);
  };
}
document.querySelectorAll("[data-search]").forEach((b) => (b.onclick = () => search(b.dataset.search)));
const pickButtons = document.querySelectorAll("[data-pick]");
function setPicker(id) {
  picking = id;
  $("pickBar").hidden = !id;
  $("map").classList.toggle("picking", Boolean(id));
  for (const b of pickButtons) b.setAttribute("aria-pressed", String(b.dataset.pick === id));
}
function cancelPick() {
  const trigger = document.querySelector(`[data-pick="${picking}"]`);
  setPicker(null);
  trigger.focus();
  say("Map selection cancelled.");
}
for (const b of pickButtons) {
  b.onclick = () => {
    if (picking === b.dataset.pick) return cancelPick();
    setPicker(b.dataset.pick);
    const hint = "Tap the map to set your " + (picking === "start" ? "starting point." : "destination.");
    $("pickHint").textContent = hint;
    say(hint);
    map.closePopup();
    $("map").focus({ preventScroll: true });
    $("map").scrollIntoView({ block: "center" });
  };
}
$("cancelPick").onclick = cancelPick;
document.addEventListener("keydown", (e) => {
  if (picking && e.key === "Escape") cancelPick();
});
document.addEventListener("focusin", (e) => {
  if (picking && !e.target.closest(".map-paper, [data-pick]")) setPicker(null);
});
map.on("click", (e) => {
  if (!picking || busy) return;
  const id = picking;
  const { lat, lng } = e.latlng.wrap();
  setEnd(id, geoItem([lat, lng]));
  document.querySelector(`[data-pick="${id}"]`).focus();
  say((id === "start" ? "Starting point" : "Destination") + " selected." +
    (base ? " Plan again to update your route." : ""));
});
document.querySelectorAll("[data-locate]").forEach(
  (b) =>
    (b.onclick = () =>
      task("Waiting for location permission…", async () => {
        if (!navigator.geolocation) throw Error("Geolocation requires a supported browser and HTTPS.");
        const pos = await new Promise((ok, fail) =>
          navigator.geolocation.getCurrentPosition(ok, fail, { timeout: 15000 }),
        );
        setEnd(b.dataset.locate, geoItem([pos.coords.latitude, pos.coords.longitude]));
        say("Current position selected.");
      })),
);
function storeSaved() {
  localStorage.setItem("explore-saved", JSON.stringify(saved));
  renderSaved();
}
document.querySelectorAll("[data-save]").forEach(
  (b) =>
    (b.onclick = () => {
      try {
        const item = endpoint(b.dataset.save);
        saved = saved.filter((s) => s.name !== item.name);
        saved.push(item);
        storeSaved();
        say("Place saved on this browser.");
      } catch (e) {
        say(e.message, true);
      }
    }),
);
function renderSaved() {
  $("savedList").replaceChildren(
    ...saved.map((s, i) => {
      const row = el("div", s.name, "entry");
      row.append(
        el("br"),
        button("Start here", () => setEnd("start", s)),
        button("End here", () => setEnd("end", s)),
        button("Forget", () => {
          saved.splice(i, 1);
          storeSaved();
        }),
      );
      return row;
    }),
  );
  if (!saved.length) $("savedList").textContent = "Use ☆ Save beside either endpoint.";
}
renderSaved();
$("savedLink").onclick = () => ($("saved").open = true);
$("reverse").onclick = () => {
  [endpoints.start, endpoints.end] = [endpoints.end, endpoints.start];
  [$("start").value, $("end").value] = [$("end").value, $("start").value];
  $("startMatches").replaceChildren();
  $("endMatches").replaceChildren();
  markBase();
  draw();
};
for (const id of ["run", "walk", "profile", "alts"]) $(id).onchange = markBase;
function requestRoute(items, withBath, alternatives = false) {
  return api("route", {
    points: items.map((x) => x.point),
    bath: withBath,
    preset: $("profile").value,
    run: Number($("run").value),
    walk: Number($("walk").value),
    alternatives,
  });
}
function acceptBase(r) {
  $("corridorLabel").hidden = false;
  base = r;
  modified = null;
  stops = [];
  bath = null;
  appliedStops = [];
  found = { places: [], baths: [] };
  staleBase = false;
  dirty = false;
  $("results").hidden = true;
  $("coverage").textContent = "";
  $("journey").hidden = false;
  render();
  fit();
}
$("plan").onclick = () =>
  task("Miso is tracing the pedestrian paths…", async () => {
    const a = endpoint("start"),
      b = endpoint("end");
    const { routes } = await requestRoute([a, b], false, $("alts").checked);
    endpoints.start = a;
    endpoints.end = b;
    acceptBase(routes[0]);
    $("alternatives").replaceChildren(
      ...(routes.length > 1
        ? routes.map((r, i) =>
            button((i ? "Alternative" : "Original") + " · " + km(r.km), () => {
              acceptBase(r);
              say("Route selected.");
            }),
          )
        : []),
    );
    say("Route planned. Find discoveries and bathing stops below.");
    document.dispatchEvent(new Event("journey-planned"));
  });
function fit() {
  if (base) map.fitBounds(L.latLngBounds([...(modified?.line || []), ...base.line]), { padding: [24, 24] });
}
$("fit").onclick = fit;
const km = (n) => n.toFixed(2) + " km";
const minutes = (n) => Math.round(n) + " min";
function draw() {
  drawMap({ base, modified, endpoints, found, stops, bath, toggle });
}
map.on("zoomend", draw);
$("overlay").onchange = draw;
$("width").addEventListener("change", draw);
function preset() {
  document
    .querySelectorAll("[name=category]")
    .forEach((n) => (n.checked = presets[$("preset").value].includes(n.value)));
}
$("preset").onchange = preset;
preset();
async function discover() {
  const button = $("discover");
  button.disabled = true;
  button.setAttribute("aria-busy", "true");
  $("discoverLabel").textContent = "Searching for places & baths…";
  $("coverage").textContent = "Checking the route and the area around your destination. This may take a moment.";
  try {
    const data = await api("discover", {
      line: base.line,
      end: endpoints.end.point,
      categories: [...document.querySelectorAll("[name=category]:checked")].map((n) => n.value),
      width: Number($("width").value),
      radius: Number($("radius").value),
      term: $("term").value,
    });
    found = data;
    $("suggestion").replaceChildren();
    $("coverage").textContent = [data.requests + " Overpass search attempt(s).", ...data.warnings].join(" ");
    $("results").hidden = false;
    renderResults();
    draw();
    const unavailable = Object.values(data.status).every((state) => state === "failed" || state === "skipped");
    if (unavailable) {
      say("Discovery unavailable. See the provider details under Along the way.", true);
      return;
    }
    say(
      data.warnings.length
        ? "Search finished with coverage limits. See the discovery notes."
        : "Search finished. Select any stops you want to visit.",
    );
  } catch (error) {
    $("coverage").textContent = "Search failed. " + error.message;
    throw error;
  } finally {
    button.removeAttribute("aria-busy");
    $("discoverLabel").textContent = "Find places & baths";
    syncButtons();
  }
}
$("discover").onclick = () => task("Searching the route and destination bath area…", discover, { allowMap: true });
for (const n of document.querySelectorAll("#preset,#width,#term,#radius,[name=category]"))
  n.addEventListener("change", () => {
    if (!$("results").hidden)
      $("coverage").textContent =
        "Search settings changed. Displaying the previous search until you find places again.";
  });
function toggle(p, bathing) {
  if (staleBase || busy) return;
  const selected = stops.some((s) => s.id === p.id) || bath?.id === p.id;
  if (!selected && !bathing && stops.length >= 9) {
    say("Choose up to nine discoveries plus one bath.", true);
    return;
  }
  stops = stops.filter((s) => s.id !== p.id);
  if (bath?.id === p.id) bath = null;
  if (!selected) {
    if (bathing) bath = p;
    else stops.push(p);
  }
  changed();
}
function changed() {
  $("suggestion").replaceChildren();
  dirty = true;
  render();
  say("Stops changed. Recalculate to update your route and export.");
}
function preference(p) {
  switch ($("preference").value) {
    case "Running station":
      return /ランステ|ランニングステーション|running station/i.test(p.name);
    case "Showers":
      return p.kind === "shower";
    case "Traditional bath":
      return p.kind === "public_bath";
    case "Private bath":
      return p.evidence["Private bath"] === "yes";
    case "No fee":
      return p.evidence.Fee === "no";
    default:
      return false;
  }
}
function renderResults() {
  for (const key of ["places", "baths"]) {
    const bathing = key === "baths",
      list = $(key);
    list.className = "results-scroll";
    const items = found[key]
      .filter(
        (p) =>
          bathing ||
          [p.name, ...p.categories].join(" ").toLowerCase().includes($("filter").value.toLowerCase()),
      )
      .sort((a, b) =>
        bathing
          ? Number(preference(b)) - Number(preference(a)) || a.dest - b.dest
          : a[$("sort").value] - b[$("sort").value],
      );
    list.replaceChildren(
      ...items.map((p) => {
        const row = el("article", undefined, "entry");
        row.append(
          el("b", p.name),
          el(
            "small",
            p.categories.join(" · ") +
              " · " +
              p.offset +
              " m from route · " +
              km(p.along / 1000) +
              " along · " +
              p.dest +
              " m from destination",
          ),
        );
        if (bathing) {
          const detail = el("details");
          detail.append(el("summary", p.kind.replaceAll("_", " ") + " · check suitability"));
          for (const [k, v] of Object.entries(p.evidence)) detail.append(el("div", k + " — " + v));
          if (/^https?:\/\//i.test(p.website || "")) detail.append(link("Venue website", p.website));
          row.append(detail);
        }
        row.append(
          link(
            p.center ? "OSM · representative centre" : "OSM · mapped point",
            "https://www.openstreetmap.org/" + p.id,
          ),
          el("br"),
        );
        const selected = stops.some((s) => s.id === p.id) || bath?.id === p.id;
        row.append(
          button(selected ? "Remove" : bathing ? "Choose bath" : "Add stop", () => toggle(p, bathing)),
          button("Show on map", () => {
            map.setView(p.point, 17);
            $("map").scrollIntoView({ block: "center" });
          }),
        );
        return row;
      }),
    );
    if (!items.length) {
      const area = bathing ? "destination bath search" : "route search";
      const outcome = found.status?.[key];
      if (outcome === "failed") list.textContent = "The " + area + " failed. Coverage is unknown.";
      else if (outcome === "skipped") list.textContent = "The " + area + " was skipped.";
      else if (found[key].length) list.textContent = "No places match your current filter.";
      else if (outcome === "partial") list.textContent = "No matches in the partial " + area + " results.";
      else list.textContent = bathing
        ? "No mapped candidates within the bath radius. You can increase it under Categories & search area."
        : "No matching discoveries in the route corridor.";
    }
  }
}
$("filter").oninput = renderResults;
$("sort").onchange = renderResults;
$("preference").onchange = renderResults;
function syncButtons() {
  for (const id of ["discover", "order", "recalc", "export", "reset", "suggest"])
    $(id).disabled = !base || staleBase || (id === "export" && dirty);
  $("alternatives").inert = staleBase;
  $("stops").inert = staleBase;
}
function render() {
  $("suggestion").replaceChildren();
  const r = modified || base;
  const summary = $("comparison");
  summary.replaceChildren();
  for (const s of [
    "Original " + km(base.km),
    ...(modified ? ["With stops " + km(r.km), "Change " + km(r.km - base.km)] : []),
  ])
    summary.append(el("span", s, "stat"));
  summary.append(
    el(
      "p",
      "Run " +
        km(r.run) +
        " · " +
        minutes(r.run_minutes) +
        "  /  Walk " +
        km(r.walk) +
        " · " +
        minutes(r.walk_minutes),
    ),
    el("p", minutes(r.walk_minutes + r.run_minutes) + " travel time, excluding stops."),
  );
  if (r.elevation) summary.append(el("p", "Elevation " + r.elevation.join("–") + " m"));
  if (r.snaps.some((n) => n > 20))
    summary.append(
      el(
        "p",
        "Snapped to mapped paths. Endpoint / stop offsets in travel order: " + r.snaps.join(", ") + " m.",
      ),
    );
  const directions = el("ol");
  r.directions.forEach((s) => directions.append(el("li", s)));
  $("directions").replaceChildren(directions);
  let previous = endpoints.start;
  for (const item of [...appliedStops, endpoints.end]) {
    const url = new URL("https://www.openstreetmap.org/directions");
    url.searchParams.set("engine", "fossgis_osrm_foot");
    url.searchParams.set("route", previous.point.join(",") + ";" + item.point.join(","));
    $("directions").append(link("Walking directions to " + item.name, url.href), el("br"));
    previous = item;
  }
  const box = $("stops");
  box.replaceChildren();
  for (const [i, p] of stops.entries()) {
    const row = el("div", i + 1 + ". " + p.name, "entry");
    for (const [delta, label] of [
      [-1, "Earlier"],
      [1, "Later"],
    ]) {
      const j = i + delta;
      if (j >= 0 && j < stops.length)
        row.append(
          button(label, () => {
            [stops[i], stops[j]] = [stops[j], stops[i]];
            changed();
          }),
        );
    }
    row.append(button("Remove", () => toggle(p, false)));
    box.append(row);
  }
  if (bath) {
    const row = el("div", "♨ Final stop · " + bath.name, "entry");
    row.append(button("Remove", () => toggle(bath, true)));
    box.append(row);
  }
  if (!stops.length && !bath) box.textContent = "Your route goes directly to the destination.";
  renderResults();
  draw();
  syncButtons();
}
$("order").onclick = () => {
  stops.sort((a, b) => a.along - b.along);
  changed();
};
$("reset").onclick = () => {
  modified = null;
  stops = [];
  bath = null;
  appliedStops = [];
  dirty = false;
  render();
  say("Original route restored.");
};
$("recalc").onclick = () =>
  task("Recalculating the journey through your stops…", async () => {
    const via = [...stops, ...(bath ? [bath] : [])];
    if (via.length) {
      const { routes } = await requestRoute([endpoints.start, ...via, endpoints.end], !!bath);
      modified = routes[0];
    } else modified = null;
    appliedStops = via;
    dirty = false;
    render();
    fit();
    say("Itinerary updated.");
  });
$("export").onclick = () => {
  const ns = "http://www.topografix.com/GPX/1/1",
    doc = document.implementation.createDocument(ns, "gpx");
  const root = doc.documentElement;
  const appName = "Run & Explore";
  root.setAttribute("creator", appName);
  root.setAttribute("version", "1.1");
  function add(parent, tag, text) {
    const n = doc.createElementNS(ns, tag);
    parent.append(n);
    if (text) n.textContent = text;
    return n;
  }
  function pt(parent, tag, p) {
    const n = add(parent, tag);
    n.setAttribute("lat", p[0]);
    n.setAttribute("lon", p[1]);
    return n;
  }
  add(
    add(root, "metadata"),
    "desc",
    "Map data © OpenStreetMap contributors, ODbL. https://www.openstreetmap.org/copyright",
  );
  for (const p of appliedStops) add(pt(root, "wpt", p.point), "name", p.name);
  const trk = add(root, "trk");
  add(trk, "name", appName);
  const seg = add(trk, "trkseg");
  for (const p of (modified || base).line) pt(seg, "trkpt", p);
  const url = URL.createObjectURL(
    new Blob([new XMLSerializer().serializeToString(doc)], { type: "application/gpx+xml" }),
  );
  const a = document.createElement("a");
  a.href = url;
  a.download = "run-and-explore.gpx";
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
};

$("budget").onchange = () => {
  $("customLabel").hidden = $("budget").value !== "custom";
  $("suggestion").replaceChildren();
};
$("customBudget").oninput = () => $("suggestion").replaceChildren();
$("suggest").onclick = () =>
  task("Checking a suggested detour against the original route…", async () => {
    $("suggestion").replaceChildren();
    const choice = $("budget").value;
    const budget =
      choice === "percent" ? base.km * 0.2 : Number(choice === "custom" ? $("customBudget").value : choice);
    if (!Number.isFinite(budget) || budget < 0 || budget > 35)
      throw Error("Choose a distance from 0 to 35 km.");
    const used = new Set([...stops, ...(bath ? [bath] : [])].map((p) => p.id));
    const types = new Set(stops.flatMap((p) => p.categories));
    const score = (p) => p.offset + (types.has(p.categories[0]) ? 100 : 0);
    const candidates = found.places.filter((p) => !used.has(p.id)).sort((a, b) => score(a) - score(b));
    if (!candidates.length || stops.length >= 9)
      throw Error("Search for places or remove a stop to make room for a suggestion.");
    const candidate = candidates[0],
      ordered = [...stops, candidate].sort((a, b) => a.along - b.along);
    const via = [...ordered, ...(bath ? [bath] : [])];
    const { routes } = await requestRoute([endpoints.start, ...via, endpoints.end], !!bath);
    const extra = routes[0].km - base.km;
    if (extra > budget) {
      say("The checked suggestion exceeds your budget. Try another category or a larger budget.");
      return;
    }
    const note = el("p", candidate.name + " · " + km(extra) + " routed change, with stops in route order.");
    $("suggestion").append(
      note,
      button("Use this itinerary", () => {
        stops = ordered;
        appliedStops = via;
        modified = routes[0];
        dirty = false;
        render();
        fit();
        say("Suggested itinerary selected.");
      }),
    );
    say("Suggestion checked. Review the routed distance before adding it.");
  });
