"""Regression tests for environment-aware CORS configuration (main.py).

Covers: dev default origin, explicit origin lists, production requiring
explicit origins, and wildcard rejection in production.
"""
import importlib
import sys

import pytest
from fastapi.middleware.cors import CORSMiddleware


@pytest.fixture()
def cors_app(monkeypatch):
    """Reload app.main with patched settings; restore original module state after."""
    from app.core import config
    from app import main as app_main

    saved = {
        "environment": config.settings.environment,
        "cors_origins": config.settings.cors_origins,
    }

    def _reload():
        return importlib.reload(app_main)

    yield _reload, monkeypatch
    # restore settings and reload so the module-level app is back to normal
    for k, v in saved.items():
        setattr(config.settings, k, v)
    importlib.reload(app_main)


def _get_cors_middleware(app):
    mw = app.user_middleware
    cors = [m for m in mw if m.cls is CORSMiddleware]
    assert cors, "CORSMiddleware not installed"
    return cors[0]


class TestDevCors:
    def test_dev_defaults_to_localhost(self, cors_app):
        reload, monkeypatch = cors_app
        from app.core import config
        monkeypatch.setattr(config.settings, "environment", "development")
        monkeypatch.setattr(config.settings, "cors_origins", "")
        mod = reload()
        kwargs = _get_cors_middleware(mod.app).kwargs
        assert kwargs["allow_origins"] == ["http://localhost:3000"]
        assert "*" not in kwargs["allow_origins"]

    def test_dev_explicit_origins_respected(self, cors_app):
        reload, monkeypatch = cors_app
        from app.core import config
        monkeypatch.setattr(config.settings, "environment", "development")
        monkeypatch.setattr(config.settings, "cors_origins", "http://a.test, http://b.test")
        mod = reload()
        kwargs = _get_cors_middleware(mod.app).kwargs
        assert kwargs["allow_origins"] == ["http://a.test", "http://b.test"]

    def test_dev_preflight_allowed(self, cors_app):
        reload, monkeypatch = cors_app
        from app.core import config
        monkeypatch.setattr(config.settings, "environment", "development")
        monkeypatch.setattr(config.settings, "cors_origins", "http://localhost:3000")
        mod = reload()
        from fastapi.testclient import TestClient
        client = TestClient(mod.app)
        r = client.options(
            "/health",
            headers={
                "Origin": "http://localhost:3000",
                "Access-Control-Request-Method": "GET",
            },
        )
        assert r.status_code == 200
        assert r.headers.get("access-control-allow-origin") == "http://localhost:3000"

    def test_dev_unknown_origin_not_allowed(self, cors_app):
        reload, monkeypatch = cors_app
        from app.core import config
        monkeypatch.setattr(config.settings, "environment", "development")
        monkeypatch.setattr(config.settings, "cors_origins", "")
        mod = reload()
        from fastapi.testclient import TestClient
        client = TestClient(mod.app)
        r = client.options(
            "/health",
            headers={"Origin": "http://evil.test", "Access-Control-Request-Method": "GET"},
        )
        assert r.headers.get("access-control-allow-origin") != "http://evil.test"
        assert r.headers.get("access-control-allow-origin") != "*"


class TestProductionCors:
    def test_prod_explicit_origins(self, cors_app):
        reload, monkeypatch = cors_app
        from app.core import config
        monkeypatch.setattr(config.settings, "environment", "production")
        monkeypatch.setattr(config.settings, "cors_origins", "https://app.datapilot.ai")
        mod = reload()
        kwargs = _get_cors_middleware(mod.app).kwargs
        assert kwargs["allow_origins"] == ["https://app.datapilot.ai"]

    def test_prod_missing_origins_fails_closed(self, cors_app):
        reload, monkeypatch = cors_app
        from app.core import config
        monkeypatch.setattr(config.settings, "environment", "production")
        monkeypatch.setattr(config.settings, "cors_origins", "")
        with pytest.raises(RuntimeError, match="CORS_ORIGINS"):
            reload()

    def test_prod_wildcard_rejected(self, cors_app):
        reload, monkeypatch = cors_app
        from app.core import config
        monkeypatch.setattr(config.settings, "environment", "production")
        monkeypatch.setattr(config.settings, "cors_origins", "*")
        with pytest.raises(RuntimeError, match="CORS_ORIGINS"):
            reload()

    def test_prod_wildcard_mixed_with_origins_stripped(self, cors_app):
        # "*" listed alongside explicit origins is stripped, never passed through
        reload, monkeypatch = cors_app
        from app.core import config
        monkeypatch.setattr(config.settings, "environment", "production")
        monkeypatch.setattr(config.settings, "cors_origins", "https://app.datapilot.ai,*")
        mod = reload()
        kwargs = _get_cors_middleware(mod.app).kwargs
        assert kwargs["allow_origins"] == ["https://app.datapilot.ai"]
        assert "*" not in kwargs["allow_origins"]
