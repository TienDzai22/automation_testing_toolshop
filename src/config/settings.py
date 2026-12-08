"""Centralised environment settings for Toolshop test runs."""

from __future__ import annotations

import os
from dataclasses import dataclass
from urllib.parse import urlsplit

from dotenv import dotenv_values


@dataclass(frozen=True)
class ToolshopSettings:
    """URLs and route conventions for one Toolshop test environment."""

    base_url: str
    api_url: str
    route_prefix: str
    environment: str
    github_footer_url: str


def _normalise_url(name: str, value: str | None) -> str:
    if not value or not value.strip():
        raise ValueError(f"{name} is required; set it in the environment or .env.")
    value = value.strip().rstrip("/")
    parsed = urlsplit(value)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc or parsed.query or parsed.fragment or parsed.username or parsed.password:
        raise ValueError(f"{name} must be an absolute HTTP(S) URL without credentials, query or fragment.")
    return value


def get_settings() -> ToolshopSettings:
    """Read .env without mutating the process environment; OS values take priority."""
    values = {**dotenv_values(), **os.environ}
    environment = (values.get("TEST_ENV") or "").strip().lower()
    if environment not in {"prod", "buggy"}:
        raise ValueError("TEST_ENV must be either 'prod' or 'buggy'.")

    prefix = (values.get("ROUTE_PREFIX") or "").strip().strip("/")
    if prefix not in {"", "#"}:
        raise ValueError("ROUTE_PREFIX must be empty or '/#'.")

    return ToolshopSettings(
        base_url=_normalise_url("BASE_URL", values.get("BASE_URL")),
        api_url=_normalise_url("API_URL", values.get("API_URL")),
        route_prefix=f"/{prefix}" if prefix else "",
        environment=environment,
        github_footer_url=_normalise_url("GITHUB_FOOTER_URL", values.get("GITHUB_FOOTER_URL")),
    )
