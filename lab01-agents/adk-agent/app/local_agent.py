import os

from google.adk.agents import Agent
from google.adk.models.lite_llm import LiteLlm

from .agent import INSTRUCTION
from .environment import list_concepts_by_contour, lookup_architecture_concept

LOCAL_MODEL = os.getenv("OLLAMA_MODEL", "ollama_chat/llama3.2")

local_agent = Agent(
    name="adk_local_agent",
    model=LiteLlm(model=LOCAL_MODEL),
    instruction=INSTRUCTION,
    tools=[lookup_architecture_concept, list_concepts_by_contour],
)
