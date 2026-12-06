"""UI checks for Toolshop authentication using an account created for this run."""

import re

import pytest
from playwright.sync_api import Page, expect

from src.config.settings import ToolshopSettings
from src.pages.account_page import AccountPage
from src.pages.login_page import LoginPage
from tests.conftest import RegisteredUser


@pytest.mark.regression
def test_authenticated_context_opens_account_for_registered_user(
    authenticated_page: Page, settings: ToolshopSettings
) -> None:
    """Objective: Restore an authenticated context.

    Precondition: A private user has logged in.
    Expected result: The account page is accessible.
    """

    account = AccountPage(authenticated_page, settings)
    account.open()

    expect(authenticated_page).to_have_url(re.compile(r"/account"))
    expect(account.profile_heading).to_be_visible()


@pytest.mark.regression
def test_login_wrong_password_for_registered_user_shows_error(
    page: Page, settings: ToolshopSettings, negative_login_user: RegisteredUser
) -> None:
    """Objective: Reject an incorrect password.

    Precondition: A private user exists.
    Expected result: An error appears and the login page remains open.
    """

    login = LoginPage(page, settings)
    login.open()
    login.login(negative_login_user.email, f"{negative_login_user.password}wrong")

    expect(login.error_message.first).to_be_visible()
    expect(page).to_have_url(re.compile(r"/auth/login"))


@pytest.mark.regression
@pytest.mark.parametrize(
    ("email", "password", "validation_message"),
    [
        ("", "ValidPassword!1", r"email.*required"),
        ("not-an-email", "ValidPassword!1", r"email.*(format|invalid)"),
        ("qa@example.test", "", r"password.*required"),
    ],
    ids=["missing-email", "malformed-email", "missing-password"],
)
def test_login_invalid_input_shows_client_validation(
    page: Page,
    settings: ToolshopSettings,
    email: str,
    password: str,
    validation_message: str,
) -> None:
    """Objective: Validate invalid login fields.

    Precondition: The login form is available.
    Expected result: The form reports the field-specific validation error and stays on login.
    """

    login = LoginPage(page, settings)
    login.open()
    login.login(email, password)

    expect(login.error_message.first).to_contain_text(re.compile(validation_message, re.IGNORECASE))
    expect(page).to_have_url(re.compile(r"/auth/login"))
