"""Configuration behavior independent of external Toolshop deployments."""

from io import StringIO

import pytest
from dotenv import dotenv_values

from src.config.settings import get_settings
from src.pages.base_page import BasePage


@pytest.fixture
def isolated_environment(monkeypatch):
    for name in ("TEST_ENV", "BASE_URL", "API_URL", "ROUTE_PREFIX", "GITHUB_FOOTER_URL"):
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr("src.config.settings.dotenv_values", lambda: {})
    monkeypatch.setenv("GITHUB_FOOTER_URL", "https://source.example.test/toolshop/")


@pytest.mark.parametrize("environment,prefix,expected", [
    ("prod", "", "http://localhost:4200/contact"),
    ("buggy", "/#/", "http://localhost:4200/#/contact"),
])
def test_configured_routes(monkeypatch, isolated_environment, environment, prefix, expected):
    """Objective: Normalize browser, API and footer URLs in both environments.

    Precondition: The environment supplies URLs and a route prefix.
    Expected result: API and footer URLs drop trailing slashes and page routes retain any hash prefix.
    """
    monkeypatch.setenv("TEST_ENV", environment)
    monkeypatch.setenv("BASE_URL", "http://localhost:4200///")
    monkeypatch.setenv("API_URL", "http://localhost:8091/")
    monkeypatch.setenv("ROUTE_PREFIX", prefix)
    settings = get_settings()
    assert settings.api_url == "http://localhost:8091"
    assert settings.github_footer_url == "https://source.example.test/toolshop"
    assert BasePage(None, settings).url_for("//contact") == expected
    if environment == "buggy":
        assert BasePage(None, settings).url_for() == "http://localhost:4200/#/"


@pytest.mark.parametrize("missing", ["BASE_URL", "API_URL"])
def test_missing_required_url(monkeypatch, isolated_environment, missing):
    """Objective: Validate required URL settings.

    Precondition: Only one required URL is absent.
    Expected result: Configuration raises ValueError naming the missing setting.
    """
    monkeypatch.setenv("TEST_ENV", "prod")
    monkeypatch.setenv("BASE_URL", "https://example.test")
    monkeypatch.setenv("API_URL", "https://api.example.test")
    monkeypatch.delenv(missing)
    with pytest.raises(ValueError, match=missing):
        get_settings()


def test_environment_overrides_dotenv(monkeypatch, isolated_environment):
    """Objective: Apply environment settings before dotenv values.

    Precondition: Both sources define conflicting settings.
    Expected result: The process environment supplies the effective settings.
    """
    content = "TEST_ENV=buggy\nBASE_URL=https://file.test\nAPI_URL=https://api.file.test\nROUTE_PREFIX=/#\n"
    monkeypatch.setattr("src.config.settings.dotenv_values", lambda: dotenv_values(stream=StringIO(content)))
    monkeypatch.setenv("TEST_ENV", "prod")
    monkeypatch.setenv("BASE_URL", "http://localhost:4200")
    monkeypatch.setenv("API_URL", "http://localhost:8091")
    monkeypatch.setenv("ROUTE_PREFIX", "")
    settings = get_settings()
    assert (settings.environment, settings.base_url, settings.api_url, settings.route_prefix) == (
        "prod", "http://localhost:4200", "http://localhost:8091", ""
    )


@pytest.mark.parametrize("name,value", [("TEST_ENV", "other"), ("BASE_URL", "not-a-url"), ("ROUTE_PREFIX", "/bad")])
def test_invalid_configuration(monkeypatch, isolated_environment, name, value):
    """Objective: Reject invalid environment, URL and route prefix settings.

    Precondition: One setting is invalid while the other settings are valid.
    Expected result: Configuration raises ValueError naming the invalid setting.
    """
    for key, item in {"TEST_ENV": "prod", "BASE_URL": "https://example.test", "API_URL": "https://api.example.test", name: value}.items():
        monkeypatch.setenv(key, item)
    with pytest.raises(ValueError, match=name):
        get_settings()
