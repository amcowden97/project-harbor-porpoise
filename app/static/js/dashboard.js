"use strict";

import { VesselMap } from "./map.js";
import { loadMapConfiguration, startVesselPolling } from "./vessel-data.js";
import { updateStats, VesselPanel } from "./vessel-panel.js";

const status = document.querySelector("#map-status");
const panel = new VesselPanel();
let basemapUnavailable = false;

function showStatus(message) {
  status.textContent = message;
  status.hidden = false;
}

async function initializeDashboard() {
  try {
    const config = await loadMapConfiguration();
    document.querySelector("#station-name").textContent = config.station_name;
    const vesselMap = new VesselMap(config, {
      onBasemapError: () => {
        basemapUnavailable = true;
        showStatus("The basemap is unavailable. Vessel counts remain available.");
      },
    });

    startVesselPolling({
      onVessels: (vessels) => {
        vesselMap.sync(vessels, (vessel) => panel.show(vessel));
        panel.refresh(vessels);
        updateStats(vessels);
        if (vessels.length === 0) panel.clear("No vessels are currently online.");
        if (!basemapUnavailable) status.hidden = true;
      },
      onError: (error) => {
        console.error(error);
        showStatus("Vessel positions are temporarily unavailable.");
      },
    });
  } catch (error) {
    console.error(error);
    showStatus("The dashboard configuration is temporarily unavailable.");
  }
}

initializeDashboard();
