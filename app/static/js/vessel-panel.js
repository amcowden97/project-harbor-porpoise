"use strict";

import { vesselTypeMeta } from "./map.js";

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

function formatPosition(vessel) {
  const latitude = `${Math.abs(vessel.latitude).toFixed(5)}° ${vessel.latitude >= 0 ? "N" : "S"}`;
  const longitude = `${Math.abs(vessel.longitude).toFixed(5)}° ${vessel.longitude >= 0 ? "E" : "W"}`;
  return `${latitude}, ${longitude}`;
}

export class VesselPanel {
  constructor() {
    this.selectedMmsi = null;
    this.empty = document.querySelector("#panel-empty");
    this.details = document.querySelector("#panel-details");
    document.querySelector("#panel-close").addEventListener("click", () => this.clear());
  }

  show(vessel) {
    const meta = vesselTypeMeta(vessel.vessel_type);
    this.selectedMmsi = vessel.mmsi;
    this.empty.hidden = true;
    this.details.hidden = false;
    document.querySelector("#panel-category").textContent = `${meta.label} vessel`;
    document.querySelector("#panel-name").textContent = vessel.name;
    document.querySelector("#panel-type").textContent = meta.label;
    document.querySelector("#panel-mmsi").textContent = vessel.mmsi;
    document.querySelector("#panel-position").textContent = formatPosition(vessel);
    document.querySelector("#panel-speed").textContent = `${vessel.speed_knots.toFixed(1)} knots`;
    document.querySelector("#panel-course").textContent = `${Math.round(vessel.course_degrees)}°`;
    const observed = new Date(vessel.observed_at);
    document.querySelector("#panel-timestamp").textContent =
      `${observed.toLocaleString()} · ${relativeTime(vessel.observed_at)}`;
  }

  refresh(vessels) {
    if (!this.selectedMmsi) return;
    const selected = vessels.find((vessel) => vessel.mmsi === this.selectedMmsi);
    if (selected) this.show(selected);
    else this.clear("The selected vessel is no longer online.");
  }

  clear(message = "Select a vessel to inspect its latest position.") {
    this.selectedMmsi = null;
    this.details.hidden = true;
    this.empty.hidden = false;
    this.empty.querySelector("p").textContent = message;
  }
}

export function updateStats(vessels) {
  const counts = vessels.reduce((summary, vessel) => {
    const category = vesselTypeMeta(vessel.vessel_type).category;
    summary[category] = (summary[category] ?? 0) + 1;
    return summary;
  }, {});
  document.querySelector("#ships-online").textContent = vessels.length;
  document.querySelector("#cargo-count").textContent = counts.cargo ?? 0;
  document.querySelector("#passenger-count").textContent = counts.passenger ?? 0;
  document.querySelector("#fishing-count").textContent = counts.fishing ?? 0;
}
