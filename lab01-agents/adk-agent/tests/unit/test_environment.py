from app.environment import (
    NOT_FOUND,
    list_concepts_by_contour,
    lookup_architecture_concept,
)


def test_lookup_existing_concept() -> None:
    result = lookup_architecture_concept("columnar-storage")
    assert result.startswith("columnar-storage [contour=analytical]:")


def test_lookup_normalizes_name() -> None:
    result = lookup_architecture_concept("  Vectorized_Execution ")
    assert result.startswith("vectorized-execution [contour=analytical]:")


def test_lookup_missing_concept() -> None:
    assert lookup_architecture_concept("data-mesh").startswith(NOT_FOUND)


def test_list_concepts_by_contour() -> None:
    result = list_concepts_by_contour("integration")
    assert result == "integration: cdc, htap"
