"use strict";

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

export function vesselTypeMeta(type) {
  return TYPE_META[String(type).toLowerCase()] ?? {
    category: "recreational",
    symbol: "▲",
    label: String(type),
  };
}

export class VesselMap {
  constructor(config, { onBasemapError } = {}) {
    this.markers = new Map();
    this.debugMarkers = new Map();
    this.showCoordinateDebug = new URLSearchParams(window.location.search).get("debug") === "coordinates";

    if (!window.maplibregl) {
      this.map = null;
      onBasemapError?.();
      return;
    }

    this.map = new window.maplibregl.Map({
      container: "map",
      center: [config.longitude, config.latitude],
      zoom: config.zoom,
      style: "https://basemaps.cartocdn.com/gl/dark-matter-gl-style/style.json",
      attributionControl: false,
    });
    this.map.addControl(new window.maplibregl.NavigationControl({ showCompass: true }), "top-right");
    this.map.addControl(new window.maplibregl.AttributionControl({ compact: true }), "bottom-left");
    this.map.on("error", () => onBasemapError?.());
  }

  sync(vessels, onSelect) {
    if (!this.map) return;
    const activeMmsis = new Set(vessels.map((vessel) => vessel.mmsi));
    this.markers.forEach((entry, mmsi) => {
      if (!activeMmsis.has(mmsi)) this.remove(mmsi);
    });
    vessels.forEach((vessel) => this.upsert(vessel, onSelect));
  }

  upsert(vessel, onSelect) {
    const position = [vessel.longitude, vessel.latitude];
    const existing = this.markers.get(vessel.mmsi);
    if (existing) {
      existing.marker.setLngLat(position);
      existing.button.onclick = () => onSelect(vessel);
      this.debugMarkers.get(vessel.mmsi)?.setLngLat(position);
      return;
    }

    const meta = vesselTypeMeta(vessel.vessel_type);
    const button = document.createElement("button");
    button.type = "button";
    button.className = `vessel-marker ${meta.category}`;
    button.setAttribute("aria-label", `${vessel.name}, ${meta.label}`);
    const symbol = document.createElement("span");
    symbol.textContent = meta.symbol;
    button.append(symbol);
    button.onclick = () => onSelect(vessel);

    const marker = new window.maplibregl.Marker({ element: button, anchor: "center" })
      .setLngLat(position)
      .addTo(this.map);
    this.markers.set(vessel.mmsi, { marker, button });

    if (this.showCoordinateDebug) {
      const point = document.createElement("span");
      point.className = "coordinate-debug-point";
      point.title = `${vessel.latitude}, ${vessel.longitude}`;
      const debugMarker = new window.maplibregl.Marker({ element: point, anchor: "center" })
        .setLngLat(position)
        .addTo(this.map);
      this.debugMarkers.set(vessel.mmsi, debugMarker);
    }
  }

  remove(mmsi) {
    this.markers.get(mmsi)?.marker.remove();
    this.markers.delete(mmsi);
    this.debugMarkers.get(mmsi)?.remove();
    this.debugMarkers.delete(mmsi);
  }
}
