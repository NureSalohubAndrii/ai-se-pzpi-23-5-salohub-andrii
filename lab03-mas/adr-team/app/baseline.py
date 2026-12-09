from google.adk import Agent
from google.adk.models.base_llm import BaseLlm
from pydantic import BaseModel

from .agents import LANGUAGE
from .schemas import AdrDraft, DevOpsReview, FrontendReview


class SoloResult(BaseModel):
    adr: AdrDraft
    fe_review: FrontendReview
    devops_review: DevOpsReview


def build_solo_agent(model: BaseLlm | str) -> Agent:
    return Agent(
        name="solo",
        model=model,
        instruction=f"""
You are a whole engineering team for Nom Nom Save in one person. For the architectural request:
1) write ONE ADR with 2-4 distinct options (each with pros and cons), a chosen_option
   matching one of the option names exactly, a decision justification, 2-5 consequences
   and assumptions;
2) as a senior frontend engineer rate readiness 1-5, list 1-5 React/TypeScript/TanStack/Zustand/UX
   risks and 2-5 concrete recommendations;
3) as a senior DevOps and security engineer list 2-5 risks across Security, Availability,
   Deploy/Rollback, Cost/Quota or Observability with concrete mitigations for Vercel,
   Fly.io, Docker, GitHub Actions or Neon PostgreSQL.
{LANGUAGE}
""",
        output_schema=SoloResult,
        output_key="solo",
    )
