import asyncio
import json
from collections.abc import AsyncGenerator

from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_response import LlmResponse
from google.genai import types

from app.agent import build_kb_workflow
from run_cli import run_once
from tests.fixtures import APPROVE, DEVOPS_REVIEW, FE_REVIEW, GOOD_ADR, REQUEST


class KbWorkflowLlm(BaseLlm):
    researcher_turn: int = 0
    seen_kb_in_architect: bool = False

    async def generate_content_async(
        self, llm_request, stream: bool = False
    ) -> AsyncGenerator[LlmResponse, None]:
        instruction = str(llm_request.config.system_instruction or "")
        if "project knowledge researcher" in instruction:
            if self.researcher_turn == 0:
                self.researcher_turn += 1
                part = types.Part(
                    function_call=types.FunctionCall(
                        name="search_knowledge",
                        args={"query": "розділення серверного і UI стану"},
                    )
                )
            else:
                part = types.Part(
                    text="- Серверні дані живуть у TanStack Query [[ADR — Розділення серверного і UI-стану#Контекст та прийняте рішення]]."
                )
            yield LlmResponse(content=types.Content(role="model", parts=[part]))
            return

        if "software architect" in instruction:
            if "TanStack Query [[ADR" in instruction:
                self.seen_kb_in_architect = True
            text = json.dumps(GOOD_ADR, ensure_ascii=False)
        elif "senior frontend engineer" in instruction:
            text = json.dumps(FE_REVIEW, ensure_ascii=False)
        elif "senior DevOps" in instruction:
            text = json.dumps(DEVOPS_REVIEW, ensure_ascii=False)
        elif "tech lead" in instruction:
            text = json.dumps(APPROVE, ensure_ascii=False)
        else:
            raise AssertionError(f"unexpected instruction: {instruction[:80]}")

        yield LlmResponse(content=types.Content(role="model", parts=[types.Part(text=text)]))


def test_kb_workflow_grounds_architect_with_researcher():
    called_queries: list[str] = []

    def search_knowledge(query: str) -> str:
        called_queries.append(query)
        return (
            '<fragment source="[[ADR — Розділення серверного і UI-стану#Контекст та прийняте рішення]]">'
            "Усі серверні дані живуть у TanStack Query.</fragment>"
        )

    model = KbWorkflowLlm(model="scripted")
    result = asyncio.run(run_once(build_kb_workflow(model, search_knowledge), REQUEST))
    assert called_queries == ["розділення серверного і UI стану"]
    assert model.seen_kb_in_architect is True
    assert result["state"]["stop_reason"] == "approved"
    assert "## Контекст із бази знань (ЛР 2)" in result["state"]["report"]
