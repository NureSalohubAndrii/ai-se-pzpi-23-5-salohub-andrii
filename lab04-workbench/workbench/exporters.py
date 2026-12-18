import re
from datetime import date
from pathlib import Path

from kb.vault import iter_notes

ADR_ID_RE = re.compile(r"\bADR-(\d+)\b", re.IGNORECASE)


def slugify(title: str) -> str:
    cleaned = re.sub(r"[^\w\s-]", "", title, flags=re.UNICODE).strip()
    return re.sub(r"\s+", " ", cleaned)[:80] or "adr"


def format_adr_id(number: int) -> str:
    return f"ADR-{number:03d}"


def _extract_adr_number(text: str) -> int | None:
    matches = [int(m.group(1)) for m in ADR_ID_RE.finditer(text)]
    return max(matches) if matches else None


def list_existing_adrs(vault: Path | None) -> list[dict]:
    if not vault or not vault.is_dir():
        return []
    adrs: list[dict] = []
    for note in iter_notes(vault):
        tags_lower = {t.lower() for t in note.tags}
        search_blob = " ".join([note.path, note.title, *note.aliases, note.body[:400]])
        num = _extract_adr_number(search_blob)
        is_adr = (
            "adr" in tags_lower
            or num is not None
            or note.title.upper().startswith("ADR")
        )
        if not is_adr:
            continue
        folder = Path(note.path).parent.as_posix()
        adrs.append(
            {
                "number": num or 0,
                "adr_id": format_adr_id(num) if num else "ADR",
                "title": note.title,
                "path": note.path,
                "folder": "" if folder == "." else folder,
                "updated": note.properties.get("updated", note.properties.get("date", "")),
                "status": note.properties.get("status", "accepted"),
                "tags": note.tags,
            }
        )
    adrs.sort(key=lambda item: (item["number"], item["title"]))
    return adrs


def next_adr_number(vault: Path | None) -> int:
    existing = list_existing_adrs(vault)
    numbers = [item["number"] for item in existing if item["number"] > 0]
    return max(numbers, default=0) + 1


def madr_filename(adr_number: int, title: str) -> str:
    slug = re.sub(r"\s+", "-", slugify(title).lower())
    return f"{format_adr_id(adr_number)}-{slug}.md"


def _madr_body(
    adr: dict,
    adr_number: int,
    fe_review: dict | None = None,
    devops_review: dict | None = None,
    verdict: dict | None = None,
    drafts: int | None = None,
    stop_reason: str = "",
) -> str:
    adr_id = format_adr_id(adr_number)
    title = str(adr.get("title", "Архітектурне рішення")).strip()
    options = adr.get("options") or []
    chosen = str(adr.get("chosen_option", "")).strip()
    decision = str(adr.get("decision", "")).strip()
    consequences = adr.get("consequences") or []
    assumptions = adr.get("assumptions") or []

    lines = [
        f"# {adr_id}: {title}",
        "",
        "## Context and Problem Statement",
        "",
        str(adr.get("context", "")).strip(),
        "",
        "## Considered Options",
        "",
        *[f"* {opt.get('name', '?')}" for opt in options],
        "",
        "## Decision Outcome",
        "",
        f'Chosen option: "**{chosen}**", because {decision}',
        "",
        "### Consequences",
        "",
        *[f"* {item}" for item in consequences],
        "",
        "### Pros and Cons of the Options",
        "",
    ]

    for opt in options:
        lines.append(f"#### {opt.get('name', '?')}")
        lines.append("")
        for pro in opt.get("pros") or []:
            lines.append(f"* Good, because {pro}")
        for con in opt.get("cons") or []:
            lines.append(f"* Bad, because {con}")
        lines.append("")

    if fe_review or devops_review or verdict:
        lines += ["## Validation (Cross-Functional Review)", ""]
    if fe_review:
        score = fe_review.get("readiness_score", "?")
        lines += [f"### Frontend Review (Readiness: {score}/5)", ""]
        for risk in fe_review.get("ux_and_state_risks") or []:
            lines.append(f"* Risk: {risk}")
        for rec in fe_review.get("recommendations") or []:
            lines.append(f"* Recommendation: {rec}")
        lines.append("")
    if devops_review:
        lines += ["### DevOps and Security Review", ""]
        for risk in devops_review.get("risks") or []:
            cat = risk.get("category", "Risk")
            desc = risk.get("description", "")
            mit = risk.get("mitigation", "")
            lines.append(f"* **{cat}**: {desc} — *Mitigation:* {mit}")
        lines.append("")
    if verdict:
        lines += ["### Tech Lead Verdict", ""]
        decision_code = verdict.get("decision", "?")
        details = []
        if drafts is not None:
            details.append(f"drafts: {drafts}")
        if stop_reason:
            details.append(f"stop_reason: {stop_reason}")
        suffix = f" ({', '.join(details)})" if details else ""
        lines.append(f"* Verdict: **{decision_code}**{suffix}")
        for comment in verdict.get("comments") or []:
            lines.append(f"* Comment: {comment}")
        lines.append("")

    if assumptions:
        lines += [
            "## More Information",
            "",
            "### Assumptions and Knowledge Base References",
            "",
            *[f"* {item}" for item in assumptions],
            "",
        ]

    return "\n".join(lines).rstrip() + "\n"


def to_madr(
    adr: dict,
    adr_number: int,
    fe_review: dict | None = None,
    devops_review: dict | None = None,
    verdict: dict | None = None,
    drafts: int | None = None,
    stop_reason: str = "",
    status: str = "proposed",
    decision_makers: str = "Архітектор ПЗ",
) -> str:
    adr_id = format_adr_id(adr_number)
    frontmatter = (
        f"---\n"
        f"status: {status}\n"
        f"date: {date.today().isoformat()}\n"
        f'decision-makers: ["{decision_makers}"]\n'
        f"tags: [adr, архітектура, generated]\n"
        f"aliases: [{adr_id}]\n"
        f"---\n\n"
    )
    return frontmatter + _madr_body(
        adr=adr,
        adr_number=adr_number,
        fe_review=fe_review,
        devops_review=devops_review,
        verdict=verdict,
        drafts=drafts,
        stop_reason=stop_reason,
    )


def to_vault_note(
    adr: dict,
    adr_number: int,
    madr: str,
    run_id: str,
    reviewer: str,
) -> str:
    adr_id = format_adr_id(adr_number)
    body = madr
    if body.startswith("---\n"):
        end = body.find("\n---\n", 4)
        if end != -1:
            body = body[end + 5 :].lstrip("\n")
    return (
        f"---\n"
        f"tags: [adr, архітектура, generated, approved]\n"
        f"aliases: [{adr_id}]\n"
        f"status: accepted\n"
        f'source: "workbench run {run_id}"\n'
        f'approved_by: "{reviewer}"\n'
        f"updated: {date.today().isoformat()}\n"
        f"---\n\n"
        f"{body.rstrip()}\n"
    )


def save_to_vault(
    vault: Path,
    note_text: str,
    title: str,
    folder: str = "Inbox",
) -> Path:
    target_dir = (vault / folder).resolve()
    if not target_dir.is_relative_to(vault.resolve()):
        raise ValueError("folder outside the vault")
    target_dir.mkdir(parents=True, exist_ok=True)
    base = slugify(title)
    path, n = target_dir / f"{base}.md", 2
    while path.exists():
        path, n = target_dir / f"{base} ({n}).md", n + 1
    path.write_text(note_text, encoding="utf-8")
    return path
