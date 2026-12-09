from typing import Literal

from pydantic import BaseModel, Field


class AdrOption(BaseModel):
    name: str = Field(description="Short distinct name of the architectural option")
    pros: list[str] = Field(
        description="Concrete advantages of this option (1-4 items)"
    )
    cons: list[str] = Field(description="Concrete trade-offs or drawbacks (1-4 items)")


class AdrDraft(BaseModel):
    title: str = Field(description="Short ADR title")
    context: str = Field(
        description="Problem statement, business drivers and technical constraints"
    )
    options: list[AdrOption] = Field(
        description="2-4 concrete architectural alternatives with pros and cons"
    )
    chosen_option: str = Field(
        description="Exact name of the selected option from the options list"
    )
    decision: str = Field(
        description="Justification of why the chosen option was selected"
    )
    consequences: list[str] = Field(
        description="2-5 concrete positive and negative consequences of the decision"
    )
    assumptions: list[str] = Field(
        description="Explicit assumptions and open questions"
    )


class FrontendReview(BaseModel):
    readiness_score: int = Field(
        ge=1,
        le=5,
        description="1 = blocks frontend or violates architecture, 5 = ready for implementation",
    )
    ux_and_state_risks: list[str] = Field(
        description="1-5 concrete risks for React/TypeScript/TanStack Query/Zustand/Zod or UX"
    )
    recommendations: list[str] = Field(
        description="2-5 concrete frontend engineering recommendations"
    )


class OperationalRisk(BaseModel):
    category: Literal[
        "Security",
        "Availability",
        "Deploy/Rollback",
        "Cost/Quota",
        "Observability",
    ]
    description: str = Field(description="Concrete operational or security risk")
    mitigation: str = Field(description="Actionable mitigation or guardrail")


class DevOpsReview(BaseModel):
    risks: list[OperationalRisk] = Field(
        description="2-5 DevOps, infrastructure or security risks relevant to this ADR"
    )


class Verdict(BaseModel):
    decision: Literal["APPROVE", "REVISE"]
    comments: list[str] = Field(
        description="At most 5 specific changes the architect must make if REVISE"
    )
