"""Environment-specific API representation verified against Toolshop OpenAPI."""

from src.config.settings import ToolshopSettings


def assert_resource_id(value: object, resource: str, settings: ToolshopSettings) -> None:
    """Check the original ID type and value without coercing between deployments."""
    if resource not in {"product", "brand", "category", "user"}:
        raise ValueError(f"Unknown resource: {resource}")
    if settings.environment == "prod":
        assert isinstance(value, str) and value.strip(), f"{resource} ID must be a nonempty string."
    else:
        assert type(value) is int and value > 0, f"{resource} ID must be a positive integer."
