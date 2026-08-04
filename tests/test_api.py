import re

from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_homepage() -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "Harbor Porpoise" in response.text
    assert 'id="map"' in response.text


def test_map_assets_are_served() -> None:
    assert client.get("/static/css/map.css").status_code == 200
    for asset in ("dashboard.js", "map.js", "vessel-data.js", "vessel-panel.js"):
        assert client.get(f"/static/js/{asset}").status_code == 200


def test_maplibre_assets_use_one_explicit_version() -> None:
    homepage = client.get("/").text
    asset_urls = re.findall(
        r"https://unpkg\.com/maplibre-gl@[^\"']+/dist/maplibre-gl\.(?:css|js)",
        homepage,
    )
    versions = [
        re.search(r"maplibre-gl@([^/]+)", asset_url).group(1) for asset_url in asset_urls
    ]

    assert versions == ["5.6.1", "5.6.1"]
    assert all("@latest/" not in asset_url for asset_url in asset_urls)


def test_frontend_reads_vessels_only_from_versioned_api() -> None:
    data_module = client.get("/static/js/vessel-data.js").text
    map_module = client.get("/static/js/map.js").text

    assert 'fetchJson("/api/v1/vessels")' in data_module
    assert "window.setInterval(poll" in data_module
    assert "fetch(" not in map_module
    assert "fixtures" not in data_module
    assert "repository" not in data_module


def test_coordinate_debug_markers_share_the_vessel_anchor() -> None:
    javascript = client.get("/static/js/map.js").text
    stylesheet = client.get("/static/css/map.css").text

    assert 'new window.maplibregl.Marker({ element: button, anchor: "center" })' in javascript
    assert 'new window.maplibregl.Marker({ element: point, anchor: "center" })' in javascript
    assert 'get("debug") === "coordinates"' in javascript
    assert ".coordinate-debug-point" in stylesheet
    assert ".vessel-marker.cargo span { transform:" not in stylesheet


def test_map_configuration_comes_from_backend_settings() -> None:
    response = client.get("/api/v1/map-config")

    assert response.status_code == 200
    assert response.json() == {
        "station_name": "Harbor Porpoise",
        "latitude": 47.6,
        "longitude": -122.5,
        "zoom": 9.5,
    }


def test_vessel_panel_exposes_core_ais_fields() -> None:
    homepage = client.get("/").text

    for element_id in (
        "panel-name",
        "panel-mmsi",
        "panel-position",
        "panel-speed",
        "panel-course",
        "panel-timestamp",
    ):
        assert f'id="{element_id}"' in homepage


def test_health() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ingestion_health() -> None:
    response = client.get("/health/ingestion")

    assert response.status_code == 200
    ingestion = response.json()["ingestion"]
    assert ingestion["configured_source"] == "fixture"
    assert ingestion["tracked_vessels"] == 5
    assert "accepted_observations" in ingestion
    assert "rejected_observations" in ingestion


def test_vessels_returns_all_fixtures() -> None:
    response = client.get("/api/v1/vessels")

    assert response.status_code == 200
    payload = response.json()
    assert len(payload["vessels"]) == 5
    assert {vessel["vessel_type"] for vessel in payload["vessels"]} == {
        "cargo",
        "fishing",
        "passenger",
        "sailing",
        "tug",
    }
    assert all(len(vessel["mmsi"]) == 9 for vessel in payload["vessels"])
