from google.adk import Agent
from google.adk.models.base_llm import BaseLlm

from .agents import LANGUAGE


def build_coordinator(model: BaseLlm | str) -> Agent:
    def expert(name: str, description: str, focus: str) -> Agent:
        return Agent(
            name=name,
            model=model,
            description=description,
            mode="single_turn",
            instruction=(
                f"You are a {focus} for the Nom Nom Save platform. "
                f"Answer the delegated request briefly and concretely, max 8 bullet points. "
                f"{LANGUAGE}"
            ),
        )

    experts = [
        expert(
            "architecture_expert",
            "Designs ADR options, trade-offs, system boundaries and data flows.",
            "software architect",
        ),
        expert(
            "frontend_expert",
            "Reviews React 19, TypeScript, TanStack Query/Router, Zustand, Zod and UX impact.",
            "senior frontend engineer",
        ),
        expert(
            "devops_security_expert",
            "Evaluates Vercel, Fly.io, Docker, CI/CD, Neon PostgreSQL, rollback and OWASP security risks.",
            "senior DevOps and application security engineer",
        ),
    ]

    return Agent(
        name="coordinator",
        model=model,
        instruction=f"""
You coordinate a team of Nom Nom Save experts: architecture_expert, frontend_expert,
devops_security_expert.
For the user's request call only the experts whose competence is actually needed,
pass each of them a focused request, then merge their answers into one consistent reply.
Do not answer expert questions yourself. Call each expert at most once.
{LANGUAGE}
""",
        sub_agents=experts,
    )
