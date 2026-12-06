"""pytest-bdd step definitions for the isolated authenticated shopping journey."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal
import re

import pytest
from playwright.sync_api import Page, Response, expect
from pytest_bdd import given, parsers, scenarios, then, when

from src.config.settings import ToolshopSettings
from src.pages.cart_page import CartPage
from src.pages.home_page import HomePage
from src.pages.product_page import ProductPage


pytestmark = pytest.mark.bdd

scenarios("../features/shopping.feature")


@dataclass
class ShoppingState:
    """Keep scenario data while all UI interactions remain in page objects."""

    home: HomePage | None = None
    product: ProductPage | None = None
    cart: CartPage | None = None
    selected_product_name: str = ""
    selected_product_price: Decimal | None = None


@pytest.fixture
def shopping_state() -> ShoppingState:
    """Give every Scenario Outline example an independent journey state."""

    return ShoppingState()


def _search_response_matches(response: Response, settings: ToolshopSettings, query: str) -> bool:
    """Identify the current catalogue response produced by one search action."""

    return response.url.startswith(f"{settings.api_url}/products") and (
        query.casefold() in response.url.casefold()
        or query.casefold() in (response.request.post_data or "").casefold()
    )


def _response_product_names(payload: object) -> list[str]:
    """Read the product names from Toolshop's documented list envelope."""

    assert isinstance(payload, dict), payload
    products = payload.get("data")
    assert isinstance(products, list) and products, payload
    names: list[str] = []
    for product in products:
        assert isinstance(product, dict), product
        name = product.get("name")
        assert isinstance(name, str) and name, product
        names.append(name)
    return names


@given("the customer views the product catalogue")
def customer_views_catalogue(
    cart_test_page: Page,
    settings: ToolshopSettings,
    shopping_state: ShoppingState,
    cleanup_cart,
) -> None:
    """Open the catalogue and initialise cart cleanup for this scenario."""

    del cleanup_cart
    shopping_state.home = HomePage(cart_test_page, settings)
    with cart_test_page.expect_response(
        lambda response: response.url.startswith(f"{settings.api_url}/products")
    ) as response_info:
        shopping_state.home.open()
    assert response_info.value.status == 200
    expect(shopping_state.home.product_headings.first).to_be_visible()


@when(parsers.parse('they search for "{query}"'))
def customer_searches_for_product(
    cart_test_page: Page,
    settings: ToolshopSettings,
    query: str,
    shopping_state: ShoppingState,
) -> None:
    """Search through the catalogue POM and prove matching cards are rendered."""

    assert shopping_state.home is not None, "The catalogue was not opened."
    with cart_test_page.expect_response(
        lambda response: _search_response_matches(response, settings, query)
    ) as response_info:
        shopping_state.home.search(query)
    response = response_info.value
    assert response.status == 200
    response_names = _response_product_names(response.json())
    expect(shopping_state.home.product_headings).to_have_count(len(response_names))
    expect(shopping_state.home.product_headings).to_have_text(response_names)
    names = shopping_state.home.get_product_names()
    assert names == response_names
    assert all(query.casefold() in name.casefold() for name in names), names


@when("they open a matching product")
def customer_opens_matching_product(
    cart_test_page: Page, settings: ToolshopSettings, shopping_state: ShoppingState
) -> None:
    """Open an in-stock current search result without relying on a product id."""

    assert shopping_state.home is not None, "No search results are available."
    result_names = shopping_state.home.get_product_names()
    assert result_names, "The search returned no matching products."

    for card_name in result_names:
        shopping_state.home.open_product_named(card_name)
        product = ProductPage(cart_test_page, settings)
        expect(product.product_name).to_have_text(card_name)
        if not product.can_add_to_cart():
            product.return_to_catalogue()
            continue

        shopping_state.selected_product_name = card_name.strip()
        shopping_state.product = product
        price = product.get_price()
        match = re.search(r"\d+(?:\.\d{1,2})?", price)
        assert match, "The selected product has no readable price."
        shopping_state.selected_product_price = Decimal(match.group())
        return

    pytest.fail("No product matching the search query is currently available to add to cart.")


@when("they add the selected product to the cart")
def customer_adds_product_to_cart(
    cart_test_page: Page, settings: ToolshopSettings, shopping_state: ShoppingState
) -> None:
    """Add the selected detail item using the product and cart page objects."""

    assert shopping_state.product is not None, "No product detail is open."
    shopping_state.product.add_to_cart()
    shopping_state.cart = CartPage(cart_test_page, settings)
    expect(shopping_state.cart.cart_link).to_be_visible()


@then("the cart shows the selected product")
def cart_shows_selected_product(shopping_state: ShoppingState) -> None:
    """Open the cart and verify its rendered line matches the selected product."""

    assert shopping_state.cart is not None, "The cart was not created."
    shopping_state.cart.open()
    expect(shopping_state.cart.product_titles.first).to_be_visible()
    expect(shopping_state.cart.product_titles.first).to_have_text(
        shopping_state.selected_product_name
    )
    expect(shopping_state.cart.quantity_inputs.first).to_have_value("1")
    assert shopping_state.selected_product_price is not None
    expect(shopping_state.cart.total_text.first).to_contain_text(
        f"{shopping_state.selected_product_price:.2f}"
    )
    total = shopping_state.cart.get_total().replace(",", "")
    match = re.search(r"\d+(?:\.\d{1,2})?", total)
    assert match and Decimal(match.group()) == shopping_state.selected_product_price, (
        "Cart total does not match the selected product's unit price."
    )
