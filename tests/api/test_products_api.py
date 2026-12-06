"""Product API contract checks using only public, documented endpoints."""

from numbers import Real
import math
import secrets

import pytest
from playwright.sync_api import APIRequestContext
from src.config.settings import ToolshopSettings
from tests.api.contracts import assert_resource_id


def _products_from_payload(payload: object) -> list[dict[str, object]]:
    """Return a typed page of products from Toolshop's documented envelope."""

    assert isinstance(payload, dict), f"Expected a JSON object, got {type(payload).__name__}."
    assert isinstance(payload.get("current_page"), int), payload
    assert isinstance(payload.get("total"), int), payload
    products = payload.get("data")
    assert isinstance(products, list), payload
    assert all(isinstance(product, dict) for product in products), "Every product must be a JSON object."
    return products


@pytest.mark.api
@pytest.mark.regression
def test_product_list_has_documented_pagination_and_product_types(
    api_context: APIRequestContext, settings: ToolshopSettings,
) -> None:
    """Objective: Retrieve paginated products.

    Precondition: The catalogue contains products.
    Expected result: Pagination and product fields match the selected API contract.
    """

    response = api_context.get("/products")

    assert response.status == 200, response.text()
    products = _products_from_payload(response.json())
    assert products, "The product list contained no products."
    product = products[0]
    assert_resource_id(product.get("id"), "product", settings)
    assert isinstance(product.get("name"), str) and product["name"].strip(), product
    assert isinstance(product.get("description"), str), product
    assert isinstance(product.get("price"), Real) and not isinstance(product["price"], bool), product
    assert math.isfinite(product["price"]) and product["price"] >= 0, product
    if settings.environment == "prod":
        assert isinstance(product.get("in_stock"), bool), product
        assert isinstance(product.get("is_rental"), bool), product
    else:
        assert type(product.get("is_rental")) is int and product["is_rental"] in {0, 1}, product
    for resource in ("brand", "category"):
        nested = product.get(resource)
        assert isinstance(nested, dict), f"Product must contain {resource}."
        assert_resource_id(nested.get("id"), resource, settings)


@pytest.mark.api
@pytest.mark.regression
def test_product_search_returns_only_names_matching_query(
    api_context: APIRequestContext,
) -> None:
    """Objective: Search products by name.

    Precondition: Matching catalogue products exist.
    Expected result: All returned names contain the query.
    """

    query = "hammer"
    response = api_context.get("/products/search", params={"q": query})

    assert response.status == 200, response.text()
    products = _products_from_payload(response.json())
    assert products, f"Search for {query!r} returned no products."
    names = [product.get("name") for product in products]
    assert all(isinstance(name, str) and query in name.casefold() for name in names), names


@pytest.mark.api
@pytest.mark.regression
def test_unknown_product_id_returns_documented_not_found_status(
    api_context: APIRequestContext, settings: ToolshopSettings,
) -> None:
    """Objective: Request an absent product.

    Precondition: The generated ID is valid for the selected API but not present.
    Expected result: The API returns HTTP 404.
    """

    alphabet = "0123456789ABCDEFGHJKMNPQRSTVWXYZ"
    product_id = ("7" + "".join(secrets.choice(alphabet) for _ in range(25))
                  if settings.environment == "prod" else str(secrets.randbelow(100_000_000) + 2_000_000_000))
    response = api_context.get(f"/products/{product_id}")

    assert response.status == 404, response.text()
    error = response.json()
    assert isinstance(error, dict) and isinstance(error.get("message"), str) and error["message"].strip()
