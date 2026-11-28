import pytest

from agent.errors import DecisionError
from agent.validator import validate_decision


def test_valid_lookup():
    validate_decision(
        {"action": "lookup_architecture_concept", "arguments": {"name": "cdc"}}
    )


def test_valid_list_by_contour():
    validate_decision(
        {"action": "list_concepts_by_contour", "arguments": {"contour": "analytical"}}
    )


def test_valid_finish():
    validate_decision(
        {"action": "finish", "arguments": {"answer": "Готова відповідь."}}
    )


@pytest.mark.parametrize(
    "decision",
    [
        {"action": "delete_files", "arguments": {}},
        {"action": "lookup_architecture_concept", "arguments": {}},
        {"action": "lookup_architecture_concept", "arguments": {"name": 42}},
        {"action": "lookup_architecture_concept", "arguments": {"name": "   "}},
        {"action": "list_concepts_by_contour", "arguments": {}},
        {"action": "finish"},
    ],
)
def test_invalid_decisions(decision):
    with pytest.raises(DecisionError):
        validate_decision(decision)
