"""Shared browser interactions for Toolshop page objects."""

from __future__ import annotations

import json

from playwright.sync_api import Locator, Page, Response

from src.config.settings import ToolshopSettings


class BasePage:
    """Base class that resolves application routes for either environment."""

    def __init__(self, page: Page, settings: ToolshopSettings) -> None:
        self.page = page
        self.settings = settings

    def url_for(self, path: str = "/") -> str:
        """Return an application URL that respects the configured route prefix."""

        normalised_path = ("/" if self.settings.route_prefix else "") if path in {"", "/"} else f"/{path.lstrip('/')}"
        route_prefix = self.settings.route_prefix.rstrip("/")
        return f"{self.settings.base_url}{route_prefix}{normalised_path}"

    def open_path(self, path: str = "/") -> Response | None:
        """Navigate to an application path and wait until its DOM is available."""

        return self.page.goto(self.url_for(path), wait_until="domcontentloaded")

    def by_test_id(self, value: str) -> Locator:
        """Return a locator using Toolshop's configured ``data-test`` attribute."""

        return self.page.get_by_test_id(value)

    def click_navigation(self, navigation_test_id: str) -> None:
        """Use a stable navigation test id, such as ``nav-contact``."""

        self.by_test_id(navigation_test_id).click()

    @property
    def github_footer_link(self) -> Locator:
        """Return Toolshop's GitHub project link, scoped to the page footer.

        The pinned self-hosted release does not expose a ``data-test`` value for
        this link.  Its semantic anchor, exact project destination, and footer
        scope are stable.  The explicit test-id branch retains compatibility
        with the public BUGGY deployment verified in Phase 7.
        """

        url = self.settings.github_footer_url
        targets = ", ".join(f"[href={json.dumps(link, ensure_ascii=False)}]" for link in (url, f"{url}/"))
        return self.page.locator(f"footer a:is({targets}), a[data-test='footer-learn-github']:is({targets})")
