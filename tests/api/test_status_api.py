"""Public API availability checks documented by the Toolshop OpenAPI contract."""

import pytest
from playwright.sync_api import APIRequestContext
from src.config.settings import ToolshopSettings
from tests.api.contracts import assert_resource_id


@pytest.mark.api
@pytest.mark.regression
def test_brands_endpoint_is_available_and_returns_brand_objects(
    api_context: APIRequestContext, settings: ToolshopSettings,
) -> None:
    """Objective: Retrieve brands.

    Precondition: The API has at least one brand.
    Expected result: A nonempty list contains brands with valid IDs and names.
    """

    response = api_context.get("/brands")

    assert response.status == 200, response.text()
    payload = response.json()
    assert isinstance(payload, list), f"Expected an array of brands, got {type(payload).__name__}."
    assert payload, "The public brands endpoint returned no brands."
    first_brand = payload[0]
    assert isinstance(first_brand, dict)
    assert_resource_id(first_brand.get("id"), "brand", settings)
    assert isinstance(first_brand.get("name"), str) and first_brand["name"].strip(), first_brand
