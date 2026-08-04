"use strict";

async function fetchJson(path) {
  const response = await fetch(path, { headers: { Accept: "application/json" } });
  if (!response.ok) throw new Error(`${path} returned ${response.status}`);
  return response.json();
}

function isValidVessel(vessel) {
  return vessel !== null && typeof vessel === "object"
    && typeof vessel.mmsi === "string" && typeof vessel.name === "string"
    && Number.isFinite(vessel.latitude) && Number.isFinite(vessel.longitude)
    && Number.isFinite(vessel.speed_knots) && Number.isFinite(vessel.course_degrees)
    && typeof vessel.vessel_type === "string"
    && typeof vessel.observed_at === "string" && !Number.isNaN(Date.parse(vessel.observed_at));
}

export async function loadMapConfiguration() {
  const config = await fetchJson("/api/v1/map-config");
  if (!Number.isFinite(config.latitude) || !Number.isFinite(config.longitude)
      || !Number.isFinite(config.zoom)) {
    throw new Error("Map configuration is malformed");
  }
  return config;
}

export async function loadVessels() {
  const payload = await fetchJson("/api/v1/vessels");
  if (!Array.isArray(payload.vessels) || !payload.vessels.every(isValidVessel)) {
    throw new Error("Vessel API returned a malformed payload");
  }
  return payload.vessels;
}

export function startVesselPolling({ onVessels, onError, intervalMs = 5000 }) {
  const poll = async () => {
    try {
      onVessels(await loadVessels());
    } catch (error) {
      onError(error);
    }
  };
  poll();
  const timer = window.setInterval(poll, intervalMs);
  return () => window.clearInterval(timer);
}
