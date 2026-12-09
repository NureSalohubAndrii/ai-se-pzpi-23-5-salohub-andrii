import asyncio

from app.agent import build_workflow
from app.baseline import build_solo_agent
from eval.run_experiment import experiment
from tests.fixtures import (
    APPROVE,
    DEVOPS_REVIEW,
    FE_REVIEW,
    GOOD_ADR,
    REQUEST,
    SOLO_RESULT,
)
from tests.scripted import ScriptedLlm


def test_experiment_collects_team_and_solo_metrics(tmp_path):
    model = ScriptedLlm(
        model="scripted",
        script={
            "whole engineering team": [SOLO_RESULT],
            "software architect": [GOOD_ADR],
            "senior frontend engineer": [FE_REVIEW],
            "senior DevOps": [DEVOPS_REVIEW],
            "tech lead": [APPROVE],
        },
    )
    rows = asyncio.run(
        experiment(
            build_workflow(model),
            build_solo_agent(model),
            [{"id": "R1", "request": REQUEST}],
            pause=0.0,
            save_reports_dir=tmp_path,
        )
    )
    assert len(rows) == 2
    by_system = {r["system"]: r for r in rows}
    assert by_system["team"]["llm_calls"] == 4
    assert by_system["solo"]["llm_calls"] == 1
    assert by_system["team"]["format_issues"] == 0
    assert by_system["solo"]["format_issues"] == 0
    assert (tmp_path / "R1_team.md").exists()
    assert (tmp_path / "R1_solo.md").exists()
