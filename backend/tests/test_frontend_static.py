from fastapi.testclient import TestClient

from app.core.config import Settings
from app.main import create_app

INDEX_HTML = "<!doctype html><html><body><div id=\"app\">opresume test build</div></body></html>"


def _client_with_dist(tmp_path) -> TestClient:
    dist = tmp_path / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text(INDEX_HTML, encoding="utf-8")
    (dist / "assets" / "app.js").write_text("console.log('ok')", encoding="utf-8")
    app = create_app(Settings(data_dir=tmp_path / "data", frontend_dist=dist))
    return TestClient(app)


def test_serves_index_for_root_and_history_urls(tmp_path):
    client = _client_with_dist(tmp_path)

    for path in ("/", "/sessions/abc", "/sessions/abc/report", "/settings"):
        response = client.get(path)
        assert response.status_code == 200, path
        assert "opresume test build" in response.text, path


def test_serves_assets_and_keeps_api_json(tmp_path):
    client = _client_with_dist(tmp_path)

    asset = client.get("/assets/app.js")
    assert asset.status_code == 200
    assert asset.text == "console.log('ok')"

    missing = client.get("/assets/missing.js")
    assert missing.status_code == 404

    # Unknown API paths must not be swallowed by the SPA fallback.
    unknown_api = client.get("/api/does-not-exist")
    assert unknown_api.status_code == 404
    assert unknown_api.headers["content-type"].startswith("application/json")

    health = client.get("/api/health")
    assert health.status_code == 200
    assert health.json() == {"status": "ok", "version": "0.1.0"}
