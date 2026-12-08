"""UI checks for Toolshop carts owned by independently registered test users."""

import re
from decimal import Decimal, ROUND_HALF_UP

import pytest
from playwright.sync_api import Page, expect

from src.config.settings import ToolshopSettings
from src.pages.cart_page import CartPage
from tests.ui.catalogue_helpers import open_available_product


def _add_first_product(page: Page, settings: ToolshopSettings) -> tuple[CartPage, Decimal, str]:
    """Add a dynamically discovered product and return its cart page object."""

    product = open_available_product(page, settings)
    name = product.get_name().strip()
    unit_price = _money(product.get_price())
    product.add_to_cart()
    return CartPage(page, settings), unit_price, name


def _money(value: str) -> Decimal:
    """Parse a UI currency amount into a two-decimal value for cart assertions."""

    match = re.search(r"(\d+(?:\.\d{1,2})?)", value.replace(",", ""))
    assert match, f"No monetary amount found in {value!r}."
    return Decimal(match.group(1)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _open_cart(cart: CartPage, cart_sync) -> None:
    """Open checkout and wait for the cart data request that renders its line items."""

    with cart_sync({"GET"}):
        cart.open()


@pytest.mark.regression
@pytest.mark.parametrize('quantity', [1, 2])
def test_cart_line_total_matches_price_times_quantity(
    cart_test_page: Page, settings: ToolshopSettings, cleanup_cart, cart_sync, quantity: int
) -> None:
    """Objective: Verify the subtotal and cart total for different quantities.

    Precondition: A fresh account has an empty cart and an in-stock product is available.
    Expected result: The line subtotal and cart total equal the unit price times quantity.
    """
    product = open_available_product(cart_test_page, settings)
    name = product.get_name().strip()
    unit_price = _money(product.get_price())
    product.set_quantity(quantity)
    product.add_to_cart()
    cart = CartPage(cart_test_page, settings)
    expect(cart.cart_link).to_be_visible()
    _open_cart(cart, cart_sync)
    expect(cart.product_titles.first).to_have_text(name)
    expect(cart.quantity_inputs.first).to_have_value(str(quantity))
    row = cart.product_titles.first.locator('xpath=ancestor::tr')
    expected_total = unit_price * quantity
    subtotal = row.locator('td').nth(-2)
    expect(subtotal).to_contain_text(f'{expected_total:.2f}')
    line_total = _money(subtotal.inner_text())
    assert line_total == expected_total, f'Line total {line_total} differs from expected {expected_total}.'
    assert _money(cart.get_total()) == expected_total


@pytest.mark.regression
def test_cart_add_product_exposes_checkout_cart_link(
    cart_test_page: Page, settings: ToolshopSettings, cleanup_cart, cart_sync
) -> None:
    """Objective: Add a product to the cart.

    Precondition: A product is available and the cart is empty.
    Expected result: The cart shows its name, quantity and total.
    """

    page = cart_test_page
    cart, unit_price, name = _add_first_product(page, settings)

    expect(cart.cart_link).to_be_visible()
    expect(cart.cart_link).to_contain_text("1")
    _open_cart(cart, cart_sync)
    expect(cart.product_titles.first).to_have_text(name)
    expect(cart.quantity_inputs.first).to_have_value("1")
    assert _money(cart.get_total()) == unit_price


@pytest.mark.regression
def test_cart_quantity_changed_updates_checkout_line_quantity(
    cart_test_page: Page, settings: ToolshopSettings, cleanup_cart, cart_sync
) -> None:
    """Objective: Update a cart item quantity.

    Precondition: A private test user's cart contains one item.
    Expected result: Quantity and total reflect two units.
    """

    page = cart_test_page
    cart, unit_price, _ = _add_first_product(page, settings)
    expect(cart.cart_link).to_be_visible()
    _open_cart(cart, cart_sync)
    expect(cart.product_titles.first).to_be_visible()
    total_before = _money(cart.get_total())

    expected_total = (unit_price * 2).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    with cart_sync({"PATCH", "PUT"}):
        cart.set_quantity(item_index=0, quantity=2)
    expect(cart.quantity_inputs.first).to_have_value("2")
    expect(cart.total_text).to_contain_text(f"{expected_total:.2f}")
    total_after = _money(cart.get_total())

    assert total_before == unit_price, (
        f"Initial cart total {total_before} did not match unit price {unit_price}."
    )
    assert total_after == expected_total, (
        f"Quantity 2 should total {unit_price * 2}, but UI rendered {total_after}."
    )


@pytest.mark.regression
def test_cart_remove_product_control_is_available_for_cart_item(
    cart_test_page: Page, settings: ToolshopSettings, cleanup_cart, cart_sync
) -> None:
    """Objective: Remove a cart item.

    Precondition: A private test user's cart contains one item.
    Expected result: No product line remains.
    """

    page = cart_test_page
    cart, _, _ = _add_first_product(page, settings)
    expect(cart.cart_link).to_be_visible()
    _open_cart(cart, cart_sync)

    expect(cart.remove_buttons.first).to_be_visible()
    cart.remove_item(item_index=0)
    expect(cart.product_titles).to_have_count(0)
