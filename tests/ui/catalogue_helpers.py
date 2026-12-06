"""Select an available product from synchronised catalogue search results."""

import pytest
from playwright.sync_api import Page, expect

from src.config.settings import ToolshopSettings
from src.pages.home_page import HomePage
from src.pages.product_page import ProductPage


def open_available_product(page: Page, settings: ToolshopSettings) -> ProductPage:
    """Search dynamic products, then open a product whose cart control is enabled."""
    home = HomePage(page, settings)
    with page.expect_response(
        lambda response: response.url.startswith(f"{settings.api_url}/products")
    ) as initial:
        home.open()
    assert initial.value.status == 200
    expect(home.product_headings.first).to_be_visible()
    for query in ("hammer", "pliers"):
        with page.expect_response(
            lambda response: response.url.startswith(f"{settings.api_url}/products")
            and (query in response.url.casefold() or query in (response.request.post_data or "").casefold())
        ) as search:
            home.search(query)
        assert search.value.status == 200
        names = [item["name"] for item in search.value.json()["data"]]
        expect(home.product_headings).to_have_text(names)
        for name in names:
            home.open_product_named(name)
            product = ProductPage(page, settings)
            expect(product.product_name).to_have_text(name)
            if product.can_add_to_cart():
                return product
            product.return_to_catalogue()
    pytest.fail("No available product in the searched catalogue results.")
