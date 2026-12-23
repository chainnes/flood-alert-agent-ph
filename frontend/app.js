const API = window.FLOOD_ALERT_API || "";
const SEVERITY_COLORS = {
  low: "#3d9a62",
  moderate: "#d4a017",
  high: "#e07a2f",
  critical: "#d64545",
};

const state = {
  map: null,
  layers: {},
  selectedSeverities: new Set(["critical", "high", "moderate", "low"]),
};

function api(path, options) {
  return fetch(`${API}${path}`, options).then(async (response) => {
    if (!response.ok) {
      const detail = await response.text();
      throw new Error(detail || response.statusText);
    }
    return response.json();
  });
}

function colorFor(severity) {
  return SEVERITY_COLORS[severity] || SEVERITY_COLORS.low;
}

function setDetail(html) {
  document.getElementById("detail").innerHTML = html;
}

function visibleSeverity(severity) {
  return state.selectedSeverities.has(severity || "low");
}

function basinStyle(feature) {
  const severity = feature.properties.severity || "low";
  return {
    color: colorFor(severity),
    weight: 2,
    fillColor: colorFor(severity),
    fillOpacity: visibleSeverity(severity) ? 0.28 : 0.04,
    opacity: visibleSeverity(severity) ? 0.95 : 0.2,
  };
}

function barangayStyle(feature) {
  const severity = feature.properties.severity || "low";
  return {
    color: "#0b1c26",
    weight: 1,
    fillColor: colorFor(severity),
    fillOpacity: visibleSeverity(severity) ? 0.75 : 0.05,
    opacity: visibleSeverity(severity) ? 1 : 0.15,
  };
}

function bindFeatureClicks(layer, kind) {
  layer.on("click", (event) => {
    const props = event.layer.feature.properties;
    if (kind === "basin") {
      setDetail(`
        <h3>${props.name}</h3>
        <p>${props.region} · ${props.island_group}</p>
        <p>Severity: <strong>${props.severity}</strong> · max score ${props.max_risk_score}</p>
        <p>24h rainfall: ${props.mm_24h} mm · inundated sample barangays: ${props.inundated_barangays}</p>
        <p class="muted">SAMPLE / SYNTHETIC basin geometry</p>
      `);
    } else if (kind === "barangay") {
      setDetail(`
        <h3>${props.name}</h3>
        <p>${props.city}, ${props.province}</p>
        <p>Severity: <strong>${props.severity}</strong> · risk score ${props.risk_score}</p>
        <p>24h rainfall: ${props.mm_24h} mm · flood overlap ${(Number(props.flood_overlap) * 100).toFixed(1)}%</p>
        <p>Sample population: ${props.population}</p>
        <p class="muted">SAMPLE / SYNTHETIC barangay</p>
      `);
    }
  });
}

async function loadScenarios() {
  const catalog = await api("/api/scenarios");
  const select = document.getElementById("scenario-select");
  select.innerHTML = catalog.scenarios
    .map((item) => `<option value="${item.scenario_id}">${item.title}</option>`)
    .join("");
}

async function refreshDashboard() {
  const [alertsPayload, advisory, dispatch, basins, barangays, flood, rivers, stations, latest] =
    await Promise.all([
      api("/api/alerts"),
      api("/api/advisory"),
      api("/api/dispatch/preview"),
      api("/api/layers/basins"),
      api("/api/layers/barangays"),
      api("/api/layers/flood-extent"),
      api("/api/layers/rivers"),
      api("/api/layers/stations"),
      api("/api/runs/latest"),
    ]);

  setDetail("Select a basin, barangay, or alert.");
  document.getElementById("headline").textContent = advisory.headline;
  document.getElementById("summary").textContent = advisory.summary;
  document.getElementById("run-meta").textContent =
    `Run ${latest.run_id.slice(0, 8)} · scenario ${latest.scenario_id} · ${alertsPayload.count} alerts · advisory mode ${advisory.mode}`;
  document.getElementById("scenario-select").value = latest.scenario_id;
  document.getElementById("dispatch-preview").textContent = JSON.stringify(dispatch, null, 2);

  renderAlerts(alertsPayload.alerts);
  renderMapLayers({ basins, barangays, flood, rivers, stations });
}

function renderAlerts(alerts) {
  const list = document.getElementById("alert-list");
  const visible = alerts.filter((alert) => visibleSeverity(alert.severity));
  if (!visible.length) {
    list.innerHTML = "<li class='muted'>No alerts match the current filters. Alerts are issued at moderate severity and above; use the map to inspect low-risk barangays.</li>";
    return;
  }
  list.innerHTML = visible
    .map(
      (alert) => `
      <li>
        <button class="${alert.severity}" data-alert-id="${alert.alert_id}" type="button">
          <div class="sev">${alert.severity} · ${alert.risk_score}</div>
          <strong>${alert.barangay_name}</strong>
          <div>${alert.city}, ${alert.province}</div>
        </button>
      </li>`
    )
    .join("");
  list.querySelectorAll("button").forEach((button) => {
    button.addEventListener("click", () => {
      const alert = alerts.find((item) => item.alert_id === button.dataset.alertId);
      if (!alert) return;
      setDetail(`
        <h3>${alert.title}</h3>
        <p>${alert.advisory}</p>
        <p>Score ${alert.risk_score} · ${alert.mm_24h} mm / 24h · overlap ${(Number(alert.flood_overlap) * 100).toFixed(1)}%</p>
      `);
      state.map.setView([alert.lat, alert.lon], 11);
    });
  });
}

function replaceLayer(name, layer) {
  if (state.layers[name]) {
    state.map.removeLayer(state.layers[name]);
  }
  state.layers[name] = layer;
  const toggle = document.getElementById(`toggle-${name}`);
  if (!toggle || toggle.checked) {
    layer.addTo(state.map);
  }
}

function renderMapLayers({ basins, barangays, flood, rivers, stations }) {
  replaceLayer(
    "basins",
    L.geoJSON(basins, {
      style: basinStyle,
      onEachFeature: (feature, layer) => bindFeatureClicks(layer, "basin"),
    })
  );
  replaceLayer(
    "flood",
    L.geoJSON(flood, {
      style: { color: "#3b82c4", weight: 1, fillColor: "#3b82c4", fillOpacity: 0.35 },
    })
  );
  replaceLayer(
    "barangays",
    L.geoJSON(barangays, {
      style: barangayStyle,
      onEachFeature: (feature, layer) => bindFeatureClicks(layer, "barangay"),
    })
  );
  replaceLayer(
    "rivers",
    L.geoJSON(rivers, { style: { color: "#7dd3fc", weight: 2 } })
  );
  replaceLayer(
    "stations",
    L.geoJSON(stations, {
      pointToLayer: (feature, latlng) =>
        L.circleMarker(latlng, { radius: 5, color: "#f8fafc", fillColor: "#38bdf8", fillOpacity: 0.9, weight: 1 }),
      onEachFeature: (feature, layer) => {
        layer.bindTooltip(feature.properties.name);
      },
    })
  );
}

function applyFilters() {
  ["basins", "barangays"].forEach((name) => {
    const layer = state.layers[name];
    if (!layer) return;
    layer.setStyle(name === "basins" ? basinStyle : barangayStyle);
  });
  api("/api/alerts").then((payload) => renderAlerts(payload.alerts)).catch(console.error);
}

function wireUi() {
  document.getElementById("severity-filters").addEventListener("change", (event) => {
    const input = event.target;
    if (input.matches("input[type=checkbox]")) {
      if (input.checked) state.selectedSeverities.add(input.value);
      else state.selectedSeverities.delete(input.value);
      applyFilters();
    }
  });

  ["basins", "barangays", "flood", "rivers", "stations"].forEach((name) => {
    document.getElementById(`toggle-${name}`).addEventListener("change", (event) => {
      const layer = state.layers[name];
      if (!layer) return;
      if (event.target.checked) layer.addTo(state.map);
      else state.map.removeLayer(layer);
    });
  });

  document.getElementById("run-pipeline").addEventListener("click", async () => {
    const button = document.getElementById("run-pipeline");
    button.disabled = true;
    try {
      const scenario_id = document.getElementById("scenario-select").value;
      await api("/api/pipeline/run", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ scenario_id, force_fallback: true }),
      });
      await refreshDashboard();
    } catch (error) {
      setDetail(`<p>Pipeline failed: ${error.message}</p>`);
    } finally {
      button.disabled = false;
    }
  });
}

async function boot() {
  state.map = L.map("map", { zoomControl: true }).setView([12.6, 122.4], 6);
  L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
    maxZoom: 18,
    attribution: "&copy; OpenStreetMap contributors",
  }).addTo(state.map);
  wireUi();
  await loadScenarios();
  await refreshDashboard();
}

boot().catch((error) => {
  document.getElementById("headline").textContent = "Unable to load Flood Alert Agent PH";
  document.getElementById("summary").textContent = error.message;
});
