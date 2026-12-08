"""Pytest fixtures shared by UI, API, and BDD tests."""

from __future__ import annotations

import secrets
import re
import json
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterator
from urllib.parse import urlsplit

import pytest
from playwright.sync_api import APIRequestContext, Browser, Error as PlaywrightError, Page, Playwright, expect

from src.config.settings import ToolshopSettings, get_settings


def pytest_addoption(parser: pytest.Parser) -> None:
    parser.addoption(
        "--publish-failure-screenshots", action="store_true",
        help="Capture masked Toolshop failure screenshots for artifact publication.",
    )


@pytest.hookimpl(wrapper=True)
def pytest_runtest_makereport(item: pytest.Function):
    report = yield
    if report.failed and report.when in {"setup", "call"} and item.config.getoption("--publish-failure-screenshots"):
        _capture_publishable_screenshot(item.funcargs)
    return report


def _capture_publishable_screenshot(fixtures: dict) -> None:
    output = fixtures.get("output_path")
    settings = fixtures.get("settings")
    if not output or not settings:
        return

    origin = urlsplit(settings.base_url)
    for page in fixtures.values():
        if not isinstance(page, Page) or page.is_closed():
            continue
        current = urlsplit(page.url)
        if (current.scheme, current.netloc) != (origin.scheme, origin.netloc):
            continue
        destination = Path(output) / "masked-failure.png"
        destination.parent.mkdir(parents=True, exist_ok=True)
        private_fields = page.locator(
            "input:not([type=range], [type=checkbox], [type=radio], [type=submit], [type=button]), "
            "textarea, [contenteditable], "
            "[data-test='nav-menu'], [data-test='user-menu'], "
            "[data-test*='token'], [data-test*='password'], [data-test*='email']"
        )
        try:
            page.screenshot(path=destination, full_page=True, mask=[private_fields], mask_color="#4b5563", timeout=5000)
        except PlaywrightError:
            continue
        return


def pytest_configure(config: pytest.Config) -> None:
    """Fail early with an actionable configuration error."""
    try:
        get_settings()
    except ValueError as exc:
        raise pytest.UsageError(str(exc)) from exc


@dataclass(frozen=True)
class RegisteredUser:
    """Credentials for an isolated account created specifically for this test run."""

    email: str
    password: str = field(repr=False)


@dataclass(frozen=True)
class AuthenticatedStorageState:
    """Worker-private persisted authentication plus any captured session storage."""

    path: Path
    session_storage: dict[str, str] = field(repr=False)


@pytest.fixture(scope="session", autouse=True)
def configure_playwright_selectors(playwright: Playwright) -> None:
    """Use Toolshop's stable ``data-test`` convention for future POM locators."""

    playwright.selectors.set_test_id_attribute("data-test")


@pytest.fixture(scope="session")
def settings() -> ToolshopSettings:
    """Provide the selected Toolshop environment configuration once per run."""

    return get_settings()


@pytest.fixture
def api_context(
    playwright: Playwright, settings: ToolshopSettings
) -> Iterator[APIRequestContext]:
    """Provide one disposable Playwright API client for an isolated test."""

    request = playwright.request.new_context(base_url=settings.api_url)
    try:
        yield request
    finally:
        request.dispose()


def _register_user(playwright: Playwright, settings: ToolshopSettings) -> RegisteredUser:
    """Register a fresh customer using the selected API's documented payload."""

    token = secrets.token_hex(8)
    user = RegisteredUser(
        email=f"ui.{token}@example.test",
        password=f"Qa!{secrets.token_urlsafe(14)}9",
    )
    registration_data = {
        "first_name": "UI",
        "last_name": "Automation",
        "email": user.email,
        "password": user.password,
        "phone": "0900000000",
        "dob": "1990-01-01",
    }
    if settings.environment == "buggy":
        registration_data.update(
            {
                "address": "Automation Street 3",
                "city": "Test City",
                "state": "QA",
                "country": "Vietnam",
                "postcode": "700000",
            }
        )
    else:
        registration_data["address"] = {
            "street": "Automation Street",
            "house_number": "3",
            "city": "Test City",
            "state": "QA",
            "country": "Vietnam",
            "postal_code": "700000",
        }

    request: APIRequestContext = playwright.request.new_context(base_url=settings.api_url)
    try:
        try:
            response = request.post("/users/register", data=registration_data)
        except PlaywrightError as exc:
            pytest.fail(f"Registration request failed ({type(exc).__name__}); request details redacted.", pytrace=False)
        assert response.status == 201, f"Could not create isolated test account: HTTP {response.status}"
    finally:
        request.dispose()
    return user


@pytest.fixture(scope="session")
def registered_user(playwright: Playwright, settings: ToolshopSettings) -> RegisteredUser:
    """One authentication account per worker session."""
    return _register_user(playwright, settings)


@pytest.fixture(scope="function")
def negative_login_user(playwright: Playwright, settings: ToolshopSettings) -> RegisteredUser:
    """Keep failed login attempts separate, including when tests are rerun."""
    return _register_user(playwright, settings)


def _worker_id(request: pytest.FixtureRequest) -> str:
    """Return a stable xdist worker name, or a useful name outside xdist."""

    worker_input = getattr(request.config, "workerinput", None)
    return worker_input.get("workerid", "master") if worker_input else "master"


@pytest.fixture(scope="session")
def authenticated_storage_state(
    browser: Browser,
    registered_user: RegisteredUser,
    request: pytest.FixtureRequest,
    settings: ToolshopSettings,
    tmp_path_factory: pytest.TempPathFactory,
) -> AuthenticatedStorageState:
    """Log in once per worker and persist the resulting browser storage state.

    Playwright persists cookies and local storage in ``storage_state``.  The buggy
    deployment uses session storage, which Playwright intentionally does not put
    in that file, so its key/value pairs are captured separately and restored by
    ``authenticated_page`` before a document is created.
    """

    worker_id = _worker_id(request)
    state_dir = tmp_path_factory.mktemp(f"auth-state-{settings.environment}-{worker_id}")
    state_path = state_dir / "storage-state.json"
    context = browser.new_context()
    page = context.new_page()
    try:
        from src.pages.login_page import LoginPage

        login = LoginPage(page, settings)
        login.open()
        login.login(registered_user.email, registered_user.password)
        expect(page).to_have_url(re.compile(r"/account"))
        session_storage = {}
        if settings.environment == "buggy":
            token = page.evaluate("sessionStorage.getItem('auth-token')")
            assert token, "BUGGY login did not create the expected session authentication."
            session_storage = {"auth-token": token}
        context.storage_state(path=state_path)
    finally:
        context.close()

    assert state_path.is_file(), "Authenticated storage state was not written."
    return AuthenticatedStorageState(path=state_path, session_storage=session_storage)


@pytest.fixture
def authenticated_page(
    new_context,
    authenticated_storage_state: AuthenticatedStorageState,
    settings: ToolshopSettings,
) -> Page:
    """Give one test an isolated page authenticated from worker-private state."""

    context = new_context(storage_state=str(authenticated_storage_state.path))
    if settings.environment == "buggy" and authenticated_storage_state.session_storage:
        parsed = urlsplit(settings.base_url)
        origin = f"{parsed.scheme}://{parsed.netloc}"
        entries = json.dumps(authenticated_storage_state.session_storage)
        context.add_init_script(
            f"""(() => {{
                if (location.origin !== {json.dumps(origin)}) return;
                for (const [key, value] of Object.entries({entries})) {{
                    sessionStorage.setItem(key, value);
                }}
            }})()"""
        )
    return context.new_page()


@pytest.fixture(scope="function")
def cart_test_page(page: Page, playwright: Playwright, settings: ToolshopSettings) -> Page:
    """Use a freshly registered account and browser context for each cart test."""
    from src.pages.login_page import LoginPage

    user = _register_user(playwright, settings)
    login = LoginPage(page, settings)
    login.open()
    login.login(user.email, user.password)
    expect(page).to_have_url(re.compile(r"/account"))
    return page


@pytest.fixture(scope="function")
def cart_sync(cart_test_page: Page, settings: ToolshopSettings):
    """Synchronize PROD cart API mutations; BUGGY stores its cart in sessionStorage."""
    @contextmanager
    def wait_for_cart(methods: set[str]):
        if settings.environment == "buggy":
            yield
            return
        with cart_test_page.expect_response(
            lambda response: response.url.startswith(f"{settings.api_url}/carts/")
            and response.request.method in methods
        ) as response_info:
            yield
        assert response_info.value.status in ({200} if methods == {"GET"} else {200, 204})

    return wait_for_cart


@pytest.fixture(scope="function")
def cleanup_cart(cart_test_page: Page, playwright: Playwright, settings: ToolshopSettings):
    """Delete only this test's PROD cart; BUGGY uses its disposable context."""

    yield
    if settings.environment == "buggy":
        return
    page = cart_test_page
    if not page.url.startswith(("http://", "https://")):
        return
    cart_id = page.evaluate("sessionStorage.getItem('cart_id')")
    if not cart_id:
        return

    request: APIRequestContext = playwright.request.new_context(base_url=settings.api_url)
    try:
        response = request.delete(f"/carts/{cart_id}")
        assert response.status in {204, 404}, f"Could not clean up test cart: HTTP {response.status}"
    finally:
        request.dispose()
