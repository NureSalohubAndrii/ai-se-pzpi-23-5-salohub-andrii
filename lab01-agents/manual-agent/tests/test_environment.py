from agent.environment import (
    NOT_FOUND,
    list_concepts_by_contour,
    lookup_architecture_concept,
)


def test_existing_concept():
    result = lookup_architecture_concept("oltp")
    assert result.startswith("oltp [contour=transactional]:")


def test_name_is_normalized():
    result = lookup_architecture_concept("  Star_Schema ")
    assert result.startswith("star-schema [contour=analytical]:")


def test_unknown_concept():
    assert lookup_architecture_concept("data-mesh").startswith(NOT_FOUND)


def test_list_concepts_by_contour_valid():
    result = list_concepts_by_contour(" Analytical ")
    assert result.startswith("analytical:")
    assert "columnar-storage" in result
    assert "star-schema" in result


def test_list_concepts_by_contour_unknown():
    assert list_concepts_by_contour("streaming").startswith(NOT_FOUND)
