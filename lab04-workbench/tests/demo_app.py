import shutil
import tempfile
from pathlib import Path

import chromadb
import streamlit as st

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

ROOT = Path(__file__).resolve().parents[1]


@st.cache_resource
def demo_service() -> WorkbenchService:
    tmp = Path(tempfile.mkdtemp(prefix="adr_workbench_demo_"))
    vault = tmp / "kb-vault"
    shutil.copytree(ROOT / "tests" / "vault", vault)
    store = KnowledgeStore(
        HashEmbedder(),
        "demo_kb",
        client=chromadb.PersistentClient(path=str(tmp / "chroma")),
    )
    index_vault(vault, store)
    tools = KnowledgeTools(store, vault, top_k=3, max_distance=0.95)
    team = ScriptedLlm(
        model="demo",
        script={
            "software architect": [GOOD_ADR],
            "frontend engineer": [FE_REVIEW],
            "DevOps and application security": [DEVOPS_REVIEW],
            "tech lead": [APPROVE],
        },
    )

    class DemoKb(ToolCallingLlm):
        async def generate_content_async(self, llm_request, stream=False):
            last = llm_request.contents[-1].parts[0] if llm_request.contents else None
            if not self.calls and not (last and last.function_response):
                query = last.text if last and last.text else "ADR-001 TanStack Query Zustand"
                self.calls = [("search_knowledge", {"query": query})]
            async for r in super().generate_content_async(llm_request, stream):
                yield r

    kb_model = DemoKb(
        model="demo",
        answer=(
            "У Nom Nom Save діє ADR-001: усі серверні дані живуть виключно в кеші TanStack Query, "
            "а Zustand зберігає лише локальний UI-стан і токени авторизації "
            "[[ADR — Розділення серверного і UI-стану#Контекст та прийняте рішення]]."
        ),
    )
    return WorkbenchService(
        build_workflow(team, kb_search=tools.search_knowledge),
        build_kb_assistant(kb_model, tools),
        HistoryStore(tmp / "history.db"),
        vault,
        "kb-vault",
    )


st.session_state.setdefault("service", demo_service())
exec((ROOT / "streamlit_app.py").read_text(encoding="utf-8"))
