import shutil
from pathlib import Path

import chromadb
import pytest

from app.agent import build_workflow
from app.kb_assistant import build_kb_assistant
from kb.embedder import HashEmbedder
from kb.indexer import index_vault
from kb.store import KnowledgeStore
from kb.tools import KnowledgeTools
from tests.fixtures import APPROVE, DEVOPS_REVIEW, FE_REVIEW, GOOD_ADR
from tests.scripted import ScriptedLlm, ToolCallingLlm
from workbench.service import WorkbenchService
from workbench.storage import HistoryStore


@pytest.fixture
def vault(tmp_path) -> Path:
    target = tmp_path / "kb-vault"
    shutil.copytree(Path(__file__).parent / "vault", target)
    return target


@pytest.fixture
def kb_tools(vault, tmp_path) -> KnowledgeTools:
    store = KnowledgeStore(
        HashEmbedder(),
        "test_kb",
        client=chromadb.PersistentClient(path=str(tmp_path / "chroma")),
    )
    index_vault(vault, store)
    return KnowledgeTools(store, vault, top_k=3, max_distance=0.95)


@pytest.fixture
def service(kb_tools, vault, tmp_path) -> WorkbenchService:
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
        calls=[("search_knowledge", {"query": "ADR-001 розділення серверного стану TanStack Query"})],
        answer=(
            "У Nom Nom Save діє ADR-001: серверні дані зберігаються в TanStack Query, "
            "а локальний UI-стан — у Zustand "
            "[[ADR — Розділення серверного і UI-стану#Контекст та прийняте рішення]]."
        ),
    )
    return WorkbenchService(
        team_agent=build_workflow(team_model, kb_search=kb_tools.search_knowledge),
        kb_agent=build_kb_assistant(kb_model, kb_tools),
        history=HistoryStore(tmp_path / "history.db"),
        vault=vault,
        vault_name="kb-vault",
    )
