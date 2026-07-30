"use strict";

const BREMERTON = { latitude: 47.565, longitude: -122.626, zoom: 10 };
const SHOW_COORDINATE_DEBUG = new URLSearchParams(window.location.search).get("debug") === "coordinates";
const TYPE_META = {
  cargo: { category: "cargo", symbol: "◆", label: "Cargo" },
  passenger: { category: "passenger", symbol: "●", label: "Passenger" },
  ferry: { category: "passenger", symbol: "●", label: "Passenger" },
  sailing: { category: "recreational", symbol: "▲", label: "Recreational" },
  recreational: { category: "recreational", symbol: "▲", label: "Recreational" },
  fishing: { category: "fishing", symbol: "■", label: "Fishing" },
  tug: { category: "tug", symbol: "⬟", label: "Tugboat" },
  tugboat: { category: "tug", symbol: "⬟", label: "Tugboat" },
};
const elements = {
  status: document.querySelector("#map-status"), empty: document.querySelector("#panel-empty"),
  details: document.querySelector("#panel-details"), name: document.querySelector("#panel-name"),
  type: document.querySelector("#panel-type"), category: document.querySelector("#panel-category"),
  speed: document.querySelector("#panel-speed"), heading: document.querySelector("#panel-heading"),
  seen: document.querySelector("#panel-seen"),
};
let map = null;
let basemapUnavailable = false;
const vesselMarkers = new Map();
const coordinateDebugMarkers = new Map();

if (typeof maplibregl === "undefined") {
  basemapUnavailable = true;
} else {
  map = new maplibregl.Map({
    container: "map", center: [BREMERTON.longitude, BREMERTON.latitude], zoom: BREMERTON.zoom,
    style: "https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json", attributionControl: false,
  });
  map.addControl(new maplibregl.NavigationControl({ showCompass: true }), "top-right");
  map.addControl(new maplibregl.AttributionControl({ compact: true }), "bottom-left");
  map.on("error", () => {
    basemapUnavailable = true;
    elements.status.textContent = "The basemap is unavailable. Vessel counts remain available.";
    elements.status.hidden = false;
  });
}

function typeMeta(type) {
  return TYPE_META[String(type).toLowerCase()] ?? { category: "recreational", symbol: "▲", label: String(type) };
}
function relativeTime(timestamp) {
  const seconds = Math.max(0, Math.floor((Date.now() - new Date(timestamp).getTime()) / 1000));
  if (seconds < 60) return "just now";
  const minutes = Math.floor(seconds / 60);
  if (minutes < 60) return `${minutes} min ago`;
  const hours = Math.floor(minutes / 60);
  if (hours < 24) return `${hours} hr ago`;
  const days = Math.floor(hours / 24);
  return `${days} day${days === 1 ? "" : "s"} ago`;
}
function showVessel(vessel) {
  const meta = typeMeta(vessel.vessel_type);
  elements.empty.hidden = true; elements.details.hidden = false;
  elements.category.textContent = `${meta.label} vessel · MMSI ${vessel.mmsi}`;
  elements.name.textContent = vessel.name; elements.type.textContent = meta.label;
  elements.speed.textContent = `${vessel.speed_knots.toFixed(1)} knots`;
  elements.heading.textContent = `${Math.round(vessel.course_degrees)}°`;
  elements.seen.textContent = relativeTime(vessel.observed_at);
}
function closePanel() { elements.details.hidden = true; elements.empty.hidden = false; }
function updateStats(vessels) {
  const counts = vessels.reduce((summary, vessel) => {
    const category = typeMeta(vessel.vessel_type).category;
    summary[category] = (summary[category] ?? 0) + 1;
    return summary;
  }, {});
  document.querySelector("#ships-online").textContent = vessels.length;
  document.querySelector("#cargo-count").textContent = counts.cargo ?? 0;
  document.querySelector("#passenger-count").textContent = counts.passenger ?? 0;
  document.querySelector("#fishing-count").textContent = counts.fishing ?? 0;
}
function addVesselMarker(vessel) {
  if (!map) return;
  const existingMarker = vesselMarkers.get(vessel.mmsi);
  if (existingMarker) {
    existingMarker.setLngLat([vessel.longitude, vessel.latitude]);
    coordinateDebugMarkers.get(vessel.mmsi)?.setLngLat([vessel.longitude, vessel.latitude]);
    return;
  }
  const meta = typeMeta(vessel.vessel_type);
  const marker = document.createElement("button");
  marker.type = "button"; marker.className = `vessel-marker ${meta.category}`;
  marker.setAttribute("aria-label", `${vessel.name}, ${meta.label}`);
  const symbol = document.createElement("span"); symbol.textContent = meta.symbol; marker.append(symbol);
  marker.addEventListener("click", () => showVessel(vessel));
  const mapMarker = new maplibregl.Marker({ element: marker, anchor: "center" })
    .setLngLat([vessel.longitude, vessel.latitude]).addTo(map);
  vesselMarkers.set(vessel.mmsi, mapMarker);
  if (SHOW_COORDINATE_DEBUG) {
    const point = document.createElement("span");
    point.className = "coordinate-debug-point";
    point.title = `${vessel.latitude}, ${vessel.longitude}`;
    const debugMarker = new maplibregl.Marker({ element: point, anchor: "center" })
      .setLngLat([vessel.longitude, vessel.latitude]).addTo(map);
    coordinateDebugMarkers.set(vessel.mmsi, debugMarker);
  }
}
function isValidVessel(vessel) {
  return vessel !== null && typeof vessel === "object"
    && typeof vessel.mmsi === "string" && typeof vessel.name === "string"
    && Number.isFinite(vessel.latitude) && Number.isFinite(vessel.longitude)
    && Number.isFinite(vessel.speed_knots) && Number.isFinite(vessel.course_degrees)
    && typeof vessel.vessel_type === "string"
    && typeof vessel.observed_at === "string" && !Number.isNaN(Date.parse(vessel.observed_at));
}
async function loadVessels() {
  try {
    const response = await fetch("/api/v1/vessels", { headers: { Accept: "application/json" } });
    if (!response.ok) throw new Error(`Vessel API returned ${response.status}`);
    const payload = await response.json();
    if (!Array.isArray(payload.vessels)) throw new Error("Vessel API returned an invalid payload");
    if (!payload.vessels.every(isValidVessel)) throw new Error("Vessel API returned a malformed vessel");
    const activeMmsis = new Set(payload.vessels.map((vessel) => vessel.mmsi));
    vesselMarkers.forEach((marker, mmsi) => {
      if (!activeMmsis.has(mmsi)) {
        marker.remove();
        vesselMarkers.delete(mmsi);
        coordinateDebugMarkers.get(mmsi)?.remove();
        coordinateDebugMarkers.delete(mmsi);
      }
    });
    payload.vessels.forEach(addVesselMarker); updateStats(payload.vessels); elements.status.hidden = true;
    if (payload.vessels.length === 0) {
      elements.empty.querySelector("p").textContent = "No vessels are currently online.";
    }
    if (basemapUnavailable) {
      elements.status.textContent = "The basemap is unavailable. Vessel counts remain available.";
      elements.status.hidden = false;
    }
  } catch (error) {
    console.error(error); elements.status.textContent = "Vessel positions are temporarily unavailable.";
  }
}
document.querySelector("#panel-close").addEventListener("click", closePanel);
loadVessels();
window.setInterval(loadVessels, 5000);
