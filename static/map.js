import { $, element, button } from "./dom.js";
export const map = L.map("map", { scrollWheelZoom: false }).setView([35.681, 139.72], 13);
const credit = element("span", $("map").dataset.credit).outerHTML;
const tiles = L.tileLayer($("map").dataset.tiles, {
  maxZoom: 19,
  attribution: credit + ' © <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
}).addTo(map);
const paths = L.layerGroup().addTo(map),
  pins = L.layerGroup().addTo(map);
let tileWarning;
tiles.on("tileerror", () => {
  if (tileWarning) return;
  tileWarning = L.control({ position: "topright" });
  tileWarning.onAdd = () => element("span", "Map tiles unavailable", "tile-warning");
  tileWarning.addTo(map);
});
tiles.on("tileload", () => {
  if (tileWarning) {
    tileWarning.remove();
    tileWarning = null;
  }
});
function marker(p, symbol, cls, label, action) {
  const icon = L.divIcon({
    className: "",
    html: element("span", symbol, "pin " + cls).outerHTML,
    iconSize: [30, 30],
    iconAnchor: [15, 27],
  });
  const m = L.marker(p, { icon, title: label, alt: label }).addTo(pins).bindTooltip(element("span", label));
  if (action) m.on("click", action);
  return m;
}
export function drawMap({ base, modified, endpoints, found, stops, bath, toggle }) {
  pins.clearLayers();
  paths.clearLayers();
  if (base && $("overlay").checked) {
    const center = map.getSize().divideBy(2);
    const metresPerPixel = map.distance(
      map.containerPointToLatLng(center),
      map.containerPointToLatLng(center.add([1, 0])),
    );
    L.polyline(base.line, {
      color: "#82985d",
      opacity: 0.23,
      interactive: false,
      weight: (2 * Number($("width").value)) / metresPerPixel,
    }).addTo(paths);
  }
  if (base) L.polyline(base.line, { color: "#3e6750", weight: 5 }).addTo(paths);
  if (modified) {
    const split = modified.split;
    L.polyline(split ? modified.line.slice(0, split + 1) : modified.line, {
      color: "#a74b60",
      dashArray: "9 7",
      weight: 5,
    }).addTo(paths);
    if (split)
      L.polyline(modified.line.slice(split), { color: "#5d4780", dashArray: "2 7", weight: 6 }).addTo(paths);
  }
  for (const [id, p] of Object.entries(endpoints))
    if (p) marker(p.point, id === "start" ? "A" : "B", "endpoint-pin", p.name);
  const items = new Map(
    [...found.places, ...found.baths, ...stops, ...(bath ? [bath] : [])].map((p) => [p.id, p]),
  );
  // Bucket dense, unselected results in screen space. Selected stops stay visible.
  const groups = new Map(),
    visible = [];
  for (const p of items.values()) {
    if (items.size < 30 || map.getZoom() >= 18 || bath?.id === p.id || stops.some((s) => s.id === p.id)) {
      visible.push(p);
      continue;
    }
    const pixel = map.project(p.point),
      cell = Math.floor(pixel.x / 48) + "," + Math.floor(pixel.y / 48);
    if (!groups.has(cell)) groups.set(cell, []);
    groups.get(cell).push(p);
  }
  for (const group of groups.values()) {
    if (group.length === 1) {
      visible.push(group[0]);
      continue;
    }
    marker(group[0].point, group.length, "cluster", group.length + " discoveries, zoom in", () =>
      map.fitBounds(
        group.map((p) => p.point),
        { maxZoom: 18, padding: [20, 20] },
      ),
    );
  }
  for (const p of visible) {
    const bathing = found.baths.some((b) => b.id === p.id) || bath?.id === p.id;
    const selected = stops.some((s) => s.id === p.id) || bath?.id === p.id;
    const cat = p.categories[0];
    const icon = bathing
      ? "♨"
      : {
          Cafés: "☕",
          "Parks & gardens": "♧",
          Shrines: "⛩",
          Temples: "寺",
          Waterfronts: "≈",
          "Drinking water": "◉",
        }[cat] || "✦";
    const m = marker(p.point, icon, (selected ? "chosen " : "") + (bathing ? "bath" : ""), p.name);
    const pop = element("div", p.name);
    pop.append(
      element("br"),
      button(selected ? "Remove stop" : bathing ? "Choose bath" : "Add stop", () => toggle(p, bathing)),
    );
    m.bindPopup(pop);
  }
}
