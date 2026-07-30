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
    assert client.get("/static/js/map.js").status_code == 200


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
    javascript = client.get("/static/js/map.js").text

    assert 'fetch("/api/v1/vessels"' in javascript
    assert "window.setInterval(loadVessels" in javascript
    assert "fixtures" not in javascript
    assert "repository" not in javascript


def test_coordinate_debug_markers_share_the_vessel_anchor() -> None:
    javascript = client.get("/static/js/map.js").text
    stylesheet = client.get("/static/css/map.css").text

    assert 'new maplibregl.Marker({ element: marker, anchor: "center" })' in javascript
    assert 'new maplibregl.Marker({ element: point, anchor: "center" })' in javascript
    assert 'get("debug") === "coordinates"' in javascript
    assert ".coordinate-debug-point" in stylesheet
    assert ".vessel-marker.cargo span { transform:" not in stylesheet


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
