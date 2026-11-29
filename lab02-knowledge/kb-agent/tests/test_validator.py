import pytest

from agent.errors import DecisionError
from agent.validator import validate_decision


def test_valid_decisions():
    validate_decision({"action": "search_knowledge", "arguments": {"query": "Neon"}})
    validate_decision(
        {"action": "search_knowledge", "arguments": {"query": "Vercel", "tag": "devops"}}
    )
    validate_decision(
        {"action": "search_knowledge", "arguments": {"query": "Neon", "tag": None}}
    )
    validate_decision({"action": "read_note", "arguments": {"path": "DevOps/Vercel.md"}})
    validate_decision({"action": "finish", "arguments": {"answer": "Готово [[Note]]."}})


@pytest.mark.parametrize(
    "decision",
    [
        {"action": "delete_note", "arguments": {"path": "a.md"}},
        {"action": "search_knowledge", "arguments": {}},
        {"action": "search_knowledge", "arguments": {"query": "x", "extra": "y"}},
        {"action": "read_note", "arguments": {"path": 123}},
        {"action": "finish", "arguments": {"answer": "   "}},
        {"action": "finish"},
    ],
)
def test_invalid_decisions(decision):
    with pytest.raises(DecisionError):
        validate_decision(decision)
