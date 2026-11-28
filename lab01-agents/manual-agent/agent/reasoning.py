import json
import os

from dotenv import load_dotenv
from google import genai
from google.genai import types

from .errors import DecisionError

load_dotenv()

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

AGENT_INSTRUCTION = """
You are the decision component of an educational AI agent about hybrid OLTP/OLAP architectures.
You do not chat. On every call you choose exactly one action.

Available actions:
1. lookup_architecture_concept
   Use it when verified information about a specific architecture concept is needed.
   Arguments: {"name": string}   e.g. "oltp", "olap", "htap", "row-storage", "columnar-storage", "star-schema", "cdc", "vectorized-execution"
2. list_concepts_by_contour
   Use it when you need to find out which concepts belong to an architectural contour.
   Arguments: {"contour": string}   one of "transactional", "analytical", "integration"
3. finish
   Use it when the verified observations are enough to reach the goal,
   when the question is general and needs no concept lookup,
   or when the environment reported that the information does not exist.
   Arguments: {"answer": string}   final answer in Ukrainian

Return valid JSON only:
{"action": "lookup_architecture_concept | list_concepts_by_contour | finish",
 "arguments": {...},
 "decision_summary": "one short sentence: why this action"}

Rules:
- Use only facts from VERIFIED OBSERVATIONS when describing specific concepts in the final answer.
- If an observation starts with NOT_FOUND, state clearly that verified data is missing; do not invent facts.
- If an observation starts with ERROR, fix your previous decision.
- Do not repeat an action with the same arguments if its result is already in VERIFIED OBSERVATIONS.
- For general conceptual questions that do not ask about specific concepts from the knowledge base, you may finish directly.
- decision_summary is one short sentence; do not reveal hidden chain-of-thought.
"""

_client: genai.Client | None = None


def get_client() -> genai.Client:
    global _client
    if _client is None:
        _client = genai.Client(
            http_options=types.HttpOptions(
                retry_options=types.HttpRetryOptions(attempts=5),
            )
        )
    return _client


def build_observation(goal: str, observations: list[str], step: int, max_steps: int) -> str:
    known = "\n".join(f"- {item}" for item in observations) or "None yet."
    return (
        f"GOAL:\n{goal}\n\n"
        f"CURRENT STEP: {step} of {max_steps}\n\n"
        f"VERIFIED OBSERVATIONS:\n{known}\n\n"
        "AVAILABLE ACTIONS: lookup_architecture_concept, list_concepts_by_contour, finish\n"
        "Choose the next action."
    )


def parse_decision(text: str | None) -> dict:
    try:
        decision = json.loads(text)
    except (json.JSONDecodeError, TypeError) as exc:
        raise DecisionError(f"invalid JSON from model: {exc}") from exc
    if not isinstance(decision, dict):
        raise DecisionError("decision must be a JSON object")
    return decision


def get_decision(goal: str, observations: list[str], step: int, max_steps: int) -> dict:
    prompt = build_observation(goal, observations, step, max_steps)
    response = get_client().models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=AGENT_INSTRUCTION,
            response_mime_type="application/json",
        ),
    )
    return parse_decision(response.text)
