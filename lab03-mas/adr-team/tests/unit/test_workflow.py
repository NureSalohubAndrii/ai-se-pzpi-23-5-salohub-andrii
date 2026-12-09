import asyncio

from app.agent import build_workflow
from app.nodes import MAX_DRAFTS
from run_cli import run_once
from tests.fixtures import (
    APPROVE,
    DEVOPS_REVIEW,
    FE_REVIEW,
    GOOD_ADR,
    REQUEST,
    REVISE,
)
from tests.scripted import ScriptedLlm


def _run(script: dict[str, list]):
    model = ScriptedLlm(model="scripted", script=script)
    return asyncio.run(run_once(build_workflow(model), REQUEST)), model


def test_approved_on_first_round():
    result, model = _run(
        {
            "software architect": [GOOD_ADR],
            "senior frontend engineer": [FE_REVIEW],
            "senior DevOps": [DEVOPS_REVIEW],
            "tech lead": [APPROVE],
        }
    )
    state = result["state"]
    assert state["stop_reason"] == "approved"
    assert state["drafts"] == 1
    assert "## DevOps та безпека" in state["report"]
    assert sorted(model.calls) == [
        "senior DevOps",
        "senior frontend engineer",
        "software architect",
        "tech lead",
    ]


def test_revise_loop_then_approve():
    result, model = _run(
        {
            "software architect": [GOOD_ADR, GOOD_ADR],
            "senior frontend engineer": [FE_REVIEW],
            "senior DevOps": [DEVOPS_REVIEW],
            "tech lead": [REVISE, APPROVE],
        }
    )
    assert result["state"]["drafts"] == 2
    assert result["state"]["stop_reason"] == "approved"
    assert model.calls.count("software architect") == 2
    assert model.calls.count("tech lead") == 2


def test_loop_is_bounded_by_max_drafts():
    result, model = _run(
        {
            "software architect": [GOOD_ADR],
            "senior frontend engineer": [FE_REVIEW],
            "senior DevOps": [DEVOPS_REVIEW],
            "tech lead": [REVISE],
        }
    )
    assert result["state"]["stop_reason"] == "max_drafts"
    assert result["state"]["drafts"] == MAX_DRAFTS
    assert model.calls.count("tech lead") == MAX_DRAFTS


def test_bad_format_goes_back_without_reviewers():
    bad = {**GOOD_ADR, "chosen_option": "Інший варіант", "consequences": ["Один"]}
    result, model = _run(
        {
            "software architect": [bad, GOOD_ADR],
            "senior frontend engineer": [FE_REVIEW],
            "senior DevOps": [DEVOPS_REVIEW],
            "tech lead": [APPROVE],
        }
    )
    assert model.calls[:2] == ["software architect", "software architect"]
    assert model.calls.count("senior frontend engineer") == 1
    assert model.calls.count("senior DevOps") == 1
    assert result["state"]["stop_reason"] == "approved"
    assert result["state"]["drafts"] == 2


def test_short_request_is_rejected_without_llm():
    model = ScriptedLlm(model="scripted", script={})
    result = asyncio.run(run_once(build_workflow(model), "кеш"))
    assert model.calls == []
    assert any("Запит відхилено" in r["text"] for r in result["trace"])


def test_too_long_request_is_rejected_without_llm():
    model = ScriptedLlm(model="scripted", script={})
    result = asyncio.run(run_once(build_workflow(model), "А" * 2500))
    assert model.calls == []
    assert any("Запит відхилено" in r["text"] for r in result["trace"])
