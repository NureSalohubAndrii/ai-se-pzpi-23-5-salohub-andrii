import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import quote

from .exporters import (
    format_adr_id,
    list_existing_adrs,
    madr_filename,
    next_adr_number,
    save_to_vault,
    to_madr,
    to_vault_note,
)
from .runner import OnEvent, RunResult, run_agent
from .storage import HistoryStore

SOURCE = re.compile(r'source="\[\[([^\]]+)\]\]" path="([^"]+)"')
CITATION = re.compile(r"\[\[([^\]]+)\]\]")


@dataclass
class Answer:
    run_id: str
    text: str
    sources: list[dict]
    invalid_citations: list[str]
    result: RunResult

    @property
    def linked_text(self) -> str:
        urls = {s["label"]: s["url"] for s in self.sources}
        note_urls = {s["label"].split("#")[0]: s["url"] for s in self.sources}

        def replace(match: re.Match) -> str:
            label = match.group(1)
            if label in urls:
                return f"[{label}]({urls[label]})"
            note_name = label.split("#")[0]
            if note_name in note_urls:
                return f"[{label}]({note_urls[note_name]})"
            return match.group(0)

        return CITATION.sub(replace, self.text)


@dataclass
class TeamRun:
    run_id: str
    adr_number: int
    adr_id: str
    adr: dict
    report: str
    madr: str
    madr_filename: str
    result: RunResult


class WorkbenchService:
    def __init__(
        self,
        team_agent,
        kb_agent,
        history: HistoryStore,
        vault: Path | None = None,
        vault_name: str = "",
    ):
        self.team_agent = team_agent
        self.kb_agent = kb_agent
        self.history = history
        self.vault = vault
        self.vault_name = vault_name

    def obsidian_url(self, path: str) -> str:
        return f"obsidian://open?vault={quote(self.vault_name)}&file={quote(path)}"

    def list_adrs(self) -> list[dict]:
        items = list_existing_adrs(self.vault)
        for item in items:
            item["url"] = self.obsidian_url(item["path"])
        return items

    def next_adr_id(self) -> str:
        return format_adr_id(next_adr_number(self.vault))

    def ask(self, question: str, on_event: OnEvent | None = None) -> Answer:
        result = run_agent(self.kb_agent, question, on_event)
        found: dict[str, str] = {}
        for output in result.tool_outputs:
            for label, path in SOURCE.findall(output):
                found[label] = path
        cited = CITATION.findall(result.final_text)
        known_notes = {label.split("#")[0] for label in found}
        invalid = sorted(
            {
                c
                for c in cited
                if c not in found and c.split("#")[0] not in known_notes
            }
        )
        sources = [
            {"label": label, "path": path, "url": self.obsidian_url(path)}
            for label, path in found.items()
        ]
        run_id = self.history.add(
            "ask",
            question,
            result.final_text,
            sum(result.llm_calls.values()),
            result.tokens,
            result.seconds,
            details={"sources": list(found), "invalid": invalid},
        )
        return Answer(run_id, result.final_text, sources, invalid, result)

    def run_team(self, request: str, on_event: OnEvent | None = None) -> TeamRun:
        result = run_agent(self.team_agent, request, on_event)
        state = result.state
        adr = state.get("adr") or {}
        report = state.get("report") or result.final_text
        adr_number = next_adr_number(self.vault)
        adr_id = format_adr_id(adr_number)
        madr = (
            to_madr(
                adr=adr,
                adr_number=adr_number,
                fe_review=state.get("fe_review"),
                devops_review=state.get("devops_review"),
                verdict=state.get("verdict"),
                drafts=state.get("drafts"),
                stop_reason=state.get("stop_reason", ""),
            )
            if adr
            else ""
        )
        filename = madr_filename(adr_number, adr.get("title", "adr")) if adr else ""
        run_id = self.history.add(
            "team",
            request,
            report,
            sum(result.llm_calls.values()),
            result.tokens,
            result.seconds,
            state.get("stop_reason", ""),
            details={
                "adr_id": adr_id if adr else "",
                "drafts": state.get("drafts"),
                "llm_calls": result.llm_calls,
            },
        )
        return TeamRun(
            run_id=run_id,
            adr_number=adr_number,
            adr_id=adr_id,
            adr=adr,
            report=report,
            madr=madr,
            madr_filename=filename,
            result=result,
        )

    def save_adr(self, run: TeamRun, reviewer: str) -> Path:
        if not self.vault:
            raise RuntimeError("vault is not configured")
        if not reviewer.strip():
            raise ValueError("reviewer name is required")
        if not run.madr:
            raise ValueError("run does not contain a valid ADR to save")
        note = to_vault_note(
            adr=run.adr,
            adr_number=run.adr_number,
            madr=run.madr,
            run_id=run.run_id,
            reviewer=reviewer.strip(),
        )
        file_title = f"{run.adr_id} — {run.adr.get('title', 'Архітектурне рішення')}"
        path = save_to_vault(self.vault, note, file_title)
        self.history.mark_saved(run.run_id, str(path))
        return path

    def rate(self, run_id: str, positive: bool) -> None:
        self.history.rate(run_id, int(positive))


def build_service() -> WorkbenchService:
    import os

    from dotenv import load_dotenv

    from app.agent import build_workflow, gemini
    from app.kb_assistant import build_kb_assistant
    from kb.tools import build_tools

    load_dotenv()
    if not os.getenv("GEMINI_API_KEY"):
        raise RuntimeError("Задайте GEMINI_API_KEY у файлі .env")
    tools = build_tools()
    team = build_workflow(gemini(), kb_search=tools.search_knowledge)
    assistant = build_kb_assistant(gemini(), tools)
    history = HistoryStore(os.getenv("WORKBENCH_DB", "workbench.db"))
    return WorkbenchService(
        team,
        assistant,
        history,
        tools.vault,
        os.getenv("OBSIDIAN_VAULT_NAME", tools.vault.name),
    )
