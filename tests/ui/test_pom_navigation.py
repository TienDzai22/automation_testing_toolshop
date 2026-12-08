"""Focused checks that exercise Page Object navigation without full UI coverage."""

import pytest
from playwright.sync_api import Page, expect

from src.config.settings import ToolshopSettings
from src.pages.base_page import BasePage
from src.pages.account_page import AccountPage
from src.pages.cart_page import CartPage
from src.pages.contact_page import ContactPage
from src.pages.home_page import HomePage
from src.pages.login_page import LoginPage
from src.pages.product_page import ProductPage


@pytest.mark.regression
def test_all_page_objects_can_be_constructed(page: Page, settings: ToolshopSettings) -> None:
    """Objective: Construct all page objects.

    Precondition: A browser page and settings are available.
    Expected result: All page objects initialise successfully.
    """

    for page_object in (
        HomePage,
        LoginPage,
        ProductPage,
        CartPage,
        ContactPage,
        AccountPage,
    ):
        page_object(page, settings)


@pytest.mark.regression
def test_page_objects_navigate_prod(page: Page, settings: ToolshopSettings) -> None:
    """Objective: Navigate through core page objects.

    Precondition: The configured application and catalogue are reachable.
    Expected result: Each page exposes its primary controls.
    """

    home = HomePage(page, settings)
    home.open()
    expect(home.search_input).to_be_visible()

    home.open_product()
    product = ProductPage(page, settings)
    expect(product.product_name).to_be_visible()
    expect(product.add_to_cart_button).to_be_visible()

    login = LoginPage(page, settings)
    login.open()
    expect(login.email_input).to_be_visible()
    expect(login.password_input).to_be_visible()

    contact = ContactPage(page, settings)
    contact.open()
    expect(contact.subject_select).to_be_visible()


@pytest.mark.regression
def test_page_objects_apply_buggy_hash_route_prefix() -> None:
    """Objective: Construct a hash route.

    Precondition: Independent BUGGY settings are provided.
    Expected result: The contact URL includes the hash route.
    """
    settings = ToolshopSettings(
        "https://example.test", "https://api.example.test", "/#", "buggy", "https://source.example.test/toolshop"
    )
    page = BasePage(None, settings)
    assert page.url_for("/contact") == "https://example.test/#/contact"
