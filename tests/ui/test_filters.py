"""UI checks for Toolshop category, sorting, and price filters."""

from decimal import Decimal
import json
from urllib.parse import parse_qs, urlsplit

import pytest
from playwright.sync_api import Page, expect

from src.config.settings import ToolshopSettings
from src.pages.home_page import HomePage


def _filter_parameters(request, settings):
    url = urlsplit(request.url)
    api = urlsplit(settings.api_url)
    if (url.scheme, url.netloc, url.path.rstrip('/')) != (
        api.scheme, api.netloc, f"{api.path.rstrip('/')}/products"
    ):
        return None
    if settings.environment == 'buggy' and request.method == 'GET':
        return {key: values[-1] for key, values in parse_qs(url.query).items()}
    if settings.environment == 'prod' and request.method == 'QUERY' and not url.query:
        try:
            return json.loads(request.post_data or '{}')
        except (ValueError, TypeError):
            return None
    return None


def _matches_filter(response, settings, key, value):
    url = urlsplit(response.url)
    api = urlsplit(settings.api_url)
    if (url.scheme, url.netloc, url.path.rstrip("/")) != (
        api.scheme, api.netloc, f"{api.path.rstrip('/')}/products"
    ):
        return False
    if settings.environment == "buggy":
        return response.request.method == "GET" and parse_qs(url.query).get(key) == [value]
    if response.request.method != "QUERY" or url.query:
        return False
    try:
        return json.loads(response.request.post_data or "{}").get(key) == value
    except (ValueError, AttributeError):
        return False


def _products_from_response(payload: object) -> list[dict[str, object]]:
    """Normalise Toolshop's paginated products response without assuming ids."""

    if isinstance(payload, list):
        return [item for item in payload if isinstance(item, dict)]
    if isinstance(payload, dict):
        products = payload.get("data", payload.get("products", []))
        if isinstance(products, list):
            return [item for item in products if isinstance(item, dict)]
    raise AssertionError(f"Unexpected products response shape: {payload!r}")


def _product_category_id(product: dict[str, object]) -> str | None:
    """Return the category id represented by either supported API shape."""

    direct_id = product.get("category_id")
    if direct_id is not None:
        return str(direct_id)
    category = product.get("category")
    if isinstance(category, dict) and category.get("id") is not None:
        return str(category["id"])
    if category is not None:
        return str(category)
    return None


@pytest.mark.regression
def test_brand_filter_displays_only_selected_brand(page: Page, settings: ToolshopSettings) -> None:
    """Objective: Filter the catalogue by brand.

    Precondition: The current catalogue includes a product with a selectable brand.
    Expected result: The response and displayed products match the selected brand.
    """
    home = HomePage(page, settings)
    with page.expect_response(
        lambda response: _filter_parameters(response.request, settings) is not None
    ) as initial_info:
        home.open()
    assert initial_info.value.status == 200
    initial_products = _products_from_response(initial_info.value.json())
    assert initial_products, 'Catalogue must contain at least one product.'
    brand = initial_products[0].get('brand')
    assert isinstance(brand, dict) and brand.get('id') is not None, 'Product must expose a brand ID.'
    brand_id = str(brand['id'])
    checkbox = page.locator(f'input[name="brand_id"][value="{brand_id}"]')
    expect(checkbox).to_be_visible()
    with page.expect_request(
        lambda request: 'by_brand' in (_filter_parameters(request, settings) or {})
    ) as request_info:
        checkbox.check()
    expect(checkbox).to_be_checked()
    request = request_info.value
    response = request.response()
    assert response is not None and response.status == 200
    products = _products_from_response(response.json())
    assert products, 'The selected brand exists in the initial catalogue; filtered results must not be empty.'
    expect(home.product_headings).to_have_text([product['name'] for product in products])
    brand_ids = [str(product.get('brand_id') or (product.get('brand') or {}).get('id')) for product in products]
    assert all(value == brand_id for value in brand_ids), f'Selected brand {brand_id}, received {brand_ids}.'
    assert _filter_parameters(request, settings).get('by_brand') == brand_id


@pytest.mark.regression
def test_category_filter_selects_an_available_category(page: Page, settings: ToolshopSettings) -> None:
    """Objective: Filter the catalogue by category.

    Precondition: A selectable category and products exist.
    Expected result: Displayed products belong to the selected category.
    """

    home = HomePage(page, settings)
    home.open()
    expect(home.product_links.first).to_be_visible(timeout=15_000)
    category_filter = home.leaf_category_filters.first
    selected_category_id = category_filter.get_attribute("value")
    assert selected_category_id, "The selected category checkbox has no category value."
    with page.expect_response(
        lambda response: _matches_filter(response, settings, "by_category", selected_category_id)
    ) as response_info:
        category_filter.check()

    expect(category_filter).to_be_checked()
    expect(home.product_links.first).to_be_visible()
    response = response_info.value
    assert response.status == 200
    products = _products_from_response(response.json())
    assert products, "The category filter response contained no products."
    category_ids = [_product_category_id(product) for product in products]
    expect(home.product_headings.first).to_have_text(products[0]["name"])
    assert home.get_product_names() == [product["name"] for product in products]
    assert all(category_id == selected_category_id for category_id in category_ids), (
        f"Category {selected_category_id} rendered products from categories {category_ids}."
    )


@pytest.mark.regression
def test_sort_price_low_to_high_orders_displayed_product_prices(
    page: Page, settings: ToolshopSettings
) -> None:
    """Objective: Sort catalogue prices in ascending order.

    Precondition: The catalogue contains products.
    Expected result: Displayed prices are in ascending order.
    """

    home = HomePage(page, settings)
    home.open()
    expect(home.product_links.first).to_be_visible()
    with page.expect_request(
        lambda request: 'sort' in (_filter_parameters(request, settings) or {})
    ) as request_info:
        home.select_sort("Price (Low - High)")
    request = request_info.value
    response = request.response()
    assert response is not None, "The sorting request did not receive a response."
    assert response.status == 200
    products = _products_from_response(response.json())
    assert products, "The sorted products response contained no products."
    first_name = products[0].get("name")
    assert isinstance(first_name, str) and first_name, products[0]

    # The response is received just before Angular replaces the old product
    # cards.  Waiting for the first response product prevents sampling a
    # stale DOM while retaining the ascending-price assertion below.
    expect(home.product_headings.first).to_have_text(first_name)

    prices = home.get_product_prices()
    assert len(prices) == len(products), "Each displayed product must have a price."
    assert len(set(prices)) >= 2, "Sorting requires at least two distinct prices."
    assert prices == sorted(prices), (
        f"Sort value={home.sort_select.input_value()}; prices are not ascending: {prices}"
    )
    assert _filter_parameters(request, settings).get('sort') == 'price,asc'


@pytest.mark.regression
def test_price_slider_limits_rendered_products_to_selected_maximum(
    page: Page, settings: ToolshopSettings
) -> None:
    """Objective: Filter products using the price range slider.

    Precondition: The catalogue and both sliders are available.
    Expected result: Every displayed product costs between 0 and 20.
    """

    home = HomePage(page, settings)
    home.open()
    expect(home.product_links.first).to_be_visible()
    initial_prices = home.get_product_prices()
    assert any(price <= Decimal('20') for price in initial_prices), 'Catalogue needs a product inside the chosen range.'
    assert any(price > Decimal('20') for price in initial_prices), 'Catalogue needs a product above the chosen range.'
    home.set_price_range(minimum=0, maximum=19)
    with page.expect_request(
        lambda request: 'between' in (_filter_parameters(request, settings) or {})
    ) as request_info:
        home.price_sliders.nth(1).press('ArrowRight')

    expect(home.price_sliders.nth(0)).to_have_attribute("aria-valuenow", "0")
    expect(home.price_sliders.nth(1)).to_have_attribute("aria-valuenow", "20")
    request = request_info.value
    response = request.response()
    assert response is not None, "The final slider request did not receive a response."
    assert response.status == 200
    products = _products_from_response(response.json())
    assert products, "No products returned for the selected price range."
    expect(home.product_headings.first).to_have_text(products[0]["name"])
    expect(home.product_links.first).to_be_visible()
    prices = home.get_product_prices()
    assert len(prices) == len(products), "Each displayed product must have a price."
    assert all(Decimal("0") <= price <= Decimal("20") for price in prices), f'Prices outside selected range 0–20: {prices}'
    assert _filter_parameters(request, settings).get('between') == 'price,0,20'
