"""Token-authenticated Toolshop API checks using an account created for this run."""

import pytest
from playwright.sync_api import APIRequestContext, Error as PlaywrightError

from src.config.settings import ToolshopSettings
from tests.api.contracts import assert_resource_id
from tests.conftest import RegisteredUser


@pytest.mark.api
@pytest.mark.regression
def test_current_user_endpoint_rejects_missing_bearer_token(
    api_context: APIRequestContext,
) -> None:
    """Objective: Request a profile without credentials.

    Precondition: No Bearer token is supplied.
    Expected result: The API rejects the request with HTTP 401.
    """

    response = api_context.get("/users/me")

    assert response.status == 401, response.text()
    error = response.json()
    assert isinstance(error, dict) and isinstance(error.get("message"), str) and error["message"].strip()


@pytest.mark.api
@pytest.mark.regression
def test_registered_user_token_authenticates_current_user_endpoint(
    api_context: APIRequestContext, registered_user: RegisteredUser, settings: ToolshopSettings
) -> None:
    """Objective: Authenticate and retrieve the current profile.

    Precondition: A private registered user exists.
    Expected result: A Bearer token returns that user's profile.
    """

    try:
        login_response = api_context.post(
            "/users/login",
            data={"email": registered_user.email, "password": registered_user.password},
        )
    except PlaywrightError as exc:
        pytest.fail(f"Login request failed ({type(exc).__name__}); request details redacted.", pytrace=False)
    assert login_response.status == 200, f"Login returned HTTP {login_response.status}."
    token_payload = login_response.json()
    access_token = token_payload.get("access_token")
    token_type = token_payload.get("token_type")
    if not isinstance(access_token, str) or not access_token.strip():
        pytest.fail("Missing or invalid access token.", pytrace=False)
    assert isinstance(token_type, str) and token_type.casefold() == "bearer", "Unexpected token type."
    expires_in = token_payload.get("expires_in")
    assert type(expires_in) in (int, float) and 0 < expires_in < float("inf"), "Invalid token expiry."

    try:
        response = api_context.get(
            "/users/me", headers={"Authorization": f"{token_type} {access_token}"}
        )
    except PlaywrightError as exc:
        pytest.fail(f"Profile request failed ({type(exc).__name__}); request details redacted.", pytrace=False)
    assert response.status == 200, f"Profile request returned HTTP {response.status}."
    profile = response.json()
    assert isinstance(profile, dict), profile
    assert_resource_id(profile.get("id"), "user", settings)
    assert profile.get("email") == registered_user.email, profile
