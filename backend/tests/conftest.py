import pytest
from fastapi.testclient import TestClient
from app.core.config import Settings, get_settings
from app.main import create_app


@pytest.fixture
def settings(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    get_settings.cache_clear()
    return Settings(data_dir=tmp_path, llm_api_key="")


@pytest.fixture
def app(settings):
    return create_app(settings)


@pytest.fixture
def client(app):
    return TestClient(app)


@pytest.fixture
def db_session(app):
    session = app.state.db.session()
    yield session
    session.close()
