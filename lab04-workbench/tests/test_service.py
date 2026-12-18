import pytest

from app.agent import build_workflow
from app.kb_assistant import build_kb_assistant
from tests.fixtures import APPROVE, DEVOPS_REVIEW, FE_REVIEW, GOOD_ADR, REQUEST
from tests.scripted import ScriptedLlm, ToolCallingLlm
from workbench.service import WorkbenchService
from workbench.storage import HistoryStore


def test_team_uses_knowledge_base_context_and_builds_madr(service):
    events = []
    run = service.run_team(REQUEST, on_event=events.append)
    assert run.adr_id == "ADR-002"
    assert run.adr["title"] == GOOD_ADR["title"]
    assert run.madr.startswith("---\nstatus: proposed")
    assert "# ADR-002:" in run.madr
    assert run.madr_filename.startswith("ADR-002-")
    assert run.result.state["kb_context"].startswith(("<fragment", "NOT_FOUND"))
    assert any(e["node"].startswith("retrieve_context") for e in events)
    record = service.history.get(run.run_id)
    assert record is not None
    assert record["stop_reason"] == "approved"


def test_ask_returns_verified_sources_and_obsidian_links(service):
    answer = service.ask("Як розділено серверний та UI-стан у Nom Nom Save?")
    labels = [s["label"] for s in answer.sources]
    assert answer.invalid_citations == []
    assert any("ADR — Розділення серверного і UI-стану" in label for label in labels)
    assert answer.sources[0]["url"].startswith("obsidian://open?vault=kb-vault&file=")
    assert "](obsidian://open?vault=kb-vault&file=" in answer.linked_text


def test_ask_flags_unverified_hallucinated_citations(kb_tools, vault, tmp_path):
    team_model = ScriptedLlm(
        model="scripted",
        script={
            "software architect": [GOOD_ADR],
            "frontend engineer": [FE_REVIEW],
            "DevOps and application security": [DEVOPS_REVIEW],
            "tech lead": [APPROVE],
        },
    )
    kb_model = ToolCallingLlm(
        model="scripted",
        calls=[("search_knowledge", {"query": "TanStack Query"})],
        answer="Це описано у [[Вигадана Нотатка#Секція]].",
    )
    svc = WorkbenchService(
        team_agent=build_workflow(team_model, kb_search=kb_tools.search_knowledge),
        kb_agent=build_kb_assistant(kb_model, kb_tools),
        history=HistoryStore(tmp_path / "h.db"),
        vault=vault,
        vault_name="kb-vault",
    )
    answer = svc.ask("Перевірка вигаданого посилання")
    assert answer.invalid_citations == ["Вигадана Нотатка#Секція"]


def test_list_adrs_returns_existing_with_obsidian_urls(service):
    adrs = service.list_adrs()
    assert len(adrs) == 1
    assert adrs[0]["adr_id"] == "ADR-001"
    assert adrs[0]["url"].startswith("obsidian://open?vault=kb-vault&file=")
    assert service.next_adr_id() == "ADR-002"


def test_save_adr_requires_reviewer_and_updates_next_number(service):
    run = service.run_team(REQUEST)
    with pytest.raises(ValueError, match="reviewer"):
        service.save_adr(run, reviewer="   ")

    path = service.save_adr(run, reviewer="Салогуб")
    assert path.parent.name == "Inbox"
    text = path.read_text(encoding="utf-8")
    assert 'approved_by: "Салогуб"' in text
    assert "aliases: [ADR-002]" in text
    assert service.history.get(run.run_id)["saved_path"] == str(path)
    assert service.next_adr_id() == "ADR-003"


def test_rate_records_feedback_in_history(service):
    answer = service.ask("Що регулює ADR-001?")
    service.rate(answer.run_id, positive=True)
    assert service.history.get(answer.run_id)["rating"] == 1
