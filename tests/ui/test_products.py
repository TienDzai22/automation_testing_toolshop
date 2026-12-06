"""UI checks for Toolshop product lists and product details."""

from decimal import Decimal

import pytest
from playwright.sync_api import Page, expect

from src.config.settings import ToolshopSettings
from src.pages.home_page import HomePage
from src.pages.product_page import ProductPage
from tests.ui.catalogue_helpers import open_available_product


@pytest.mark.smoke
@pytest.mark.regression
def test_product_list_available_displays_product_cards(page: Page, settings: ToolshopSettings) -> None:
    """Objective: Display the catalogue.

    Precondition: The application is reachable and has products.
    Expected result: Product cards show names and prices.
    """

    home = HomePage(page, settings)
    home.open()

    expect(home.product_links.first).to_be_visible()
    expect(home.product_headings.first).to_be_visible()
    assert home.get_product_prices(), "Product cards must display prices."


@pytest.mark.regression
def test_product_detail_opened_from_list_displays_product_information(
    page: Page, settings: ToolshopSettings
) -> None:
    """Objective: Open a product from the catalogue.

    Precondition: A product card is available.
    Expected result: The detail name and price match the card and its description is visible.
    """

    home = HomePage(page, settings)
    home.open()
    expect(home.product_links.first).to_be_visible()
    selected_name = home.get_first_product_name().strip()
    selected_price = home.get_product_prices()[0]
    home.open_product()
    product = ProductPage(page, settings)

    expect(product.product_name).to_have_text(selected_name)
    expect(product.price_text.first).to_be_visible()
    expect(product.add_to_cart_button).to_be_visible()
    assert Decimal(product.get_price().strip().replace("$", "")) == selected_price
    assert product.get_description(), "The product detail page did not provide a description."


@pytest.mark.regression
def test_product_quantity_changed_updates_accessible_quantity_control(
    page: Page, settings: ToolshopSettings
) -> None:
    """Objective: Select a product quantity.

    Precondition: A product detail page is available.
    Expected result: The quantity control shows the selected value.
    """

    product = open_available_product(page, settings)
    product.set_quantity(2)

    expect(product.quantity_input).to_have_value("2")
    expect(product.add_to_cart_button).to_be_enabled()
