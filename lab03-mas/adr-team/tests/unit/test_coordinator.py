import asyncio
from collections.abc import AsyncGenerator

from google.adk.models.base_llm import BaseLlm
from google.adk.models.llm_response import LlmResponse
from google.genai import types

from app.coordinator import build_coordinator
from run_cli import run_once


class CallingLlm(BaseLlm):
    turn: int = 0

    async def generate_content_async(
        self, llm_request, stream: bool = False
    ) -> AsyncGenerator[LlmResponse, None]:
        instruction = str(llm_request.config.system_instruction or "")
        if "senior frontend engineer" in instruction:
            part = types.Part(text="- Тримати серверні дані лише у TanStack Query.")
        elif self.turn == 0:
            self.turn += 1
            part = types.Part(
                function_call=types.FunctionCall(
                    name="frontend_expert",
                    args={"request": "Як розділити TanStack Query і Zustand?"},
                )
            )
        else:
            part = types.Part(
                text="Підсумок: серверні дані зберігаються у TanStack Query, UI-стан у Zustand."
            )
        yield LlmResponse(content=types.Content(role="model", parts=[part]))


def test_coordinator_delegates_only_to_needed_expert():
    result = asyncio.run(
        run_once(
            build_coordinator(CallingLlm(model="scripted")),
            "Як розділити стан у React-клієнті Nom Nom Save?",
        )
    )
    authors = [s["author"] for s in result["trace"]]
    assert "frontend_expert" in authors
    assert "devops_security_expert" not in authors
    assert "architecture_expert" not in authors
    assert result["trace"][-1]["text"].startswith("Підсумок:")
