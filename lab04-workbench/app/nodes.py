from google.adk import Context, Event

MAX_DRAFTS = 3
MAX_REQUEST_CHARS = 2000


def as_text(node_input) -> str:
    if hasattr(node_input, "parts"):
        return "".join(p.text or "" for p in node_input.parts or [])
    return str(node_input or "")


def intake(ctx: Context, node_input) -> Event:
    text = as_text(node_input).strip()
    ctx.state["drafts"] = 0
    ctx.state["feedback"] = ""
    ctx.state["format_issues"] = []
    ctx.state["kb_context"] = ""
    if len(text) < 15:
        return Event(
            route="reject",
            output="Опишіть архітектурну задачу щонайменше одним змістовним реченням (від 15 символів).",
        )
    if len(text) > MAX_REQUEST_CHARS:
        return Event(
            route="reject",
            output=f"Запит довший за {MAX_REQUEST_CHARS} символів; скоротіть формулювання.",
        )
    ctx.state["request"] = text
    return Event(route="ok", output=text)


def format_issues(adr: dict) -> list[str]:
    issues: list[str] = []
    for field in ("title", "context", "chosen_option", "decision"):
        if not str(adr.get(field, "")).strip():
            issues.append(f"Порожнє обов'язкове поле {field}.")

    options = adr.get("options") or []
    if not 2 <= len(options) <= 4:
        issues.append(f"Потрібно 2-4 альтернативи в options, отримано {len(options)}.")

    names: list[str] = []
    seen: set[str] = set()
    for i, opt in enumerate(options, 1):
        name = str(opt.get("name", "")).strip()
        if not name:
            issues.append(f"Альтернатива {i} не має назви.")
        else:
            key = name.lower()
            if key in seen:
                issues.append(f"Дублювання назви альтернативи: {name}.")
            seen.add(key)
            names.append(name)
        pros = [p for p in (opt.get("pros") or []) if str(p).strip()]
        cons = [c for c in (opt.get("cons") or []) if str(c).strip()]
        if not pros:
            issues.append(f"Альтернатива {i} ({name or '?'}) не має переваг (pros).")
        if not cons:
            issues.append(f"Альтернатива {i} ({name or '?'}) не має недоліків (cons).")

    chosen = str(adr.get("chosen_option", "")).strip().lower()
    if chosen and names and chosen not in seen:
        issues.append(
            f"Обраний варіант '{adr.get('chosen_option')}' відсутній серед назв у options."
        )

    consequences = [c for c in (adr.get("consequences") or []) if str(c).strip()]
    if not 2 <= len(consequences) <= 5:
        issues.append(
            f"Потрібно 2-5 наслідків у consequences, отримано {len(consequences)}."
        )
    return issues


def format_check(ctx: Context, node_input) -> Event:
    ctx.state["drafts"] = ctx.state.get("drafts", 0) + 1
    issues = format_issues(node_input or {})
    if issues and ctx.state["drafts"] < MAX_DRAFTS:
        ctx.state["feedback"] = "Виправ структуру ADR: " + " ".join(issues)
        return Event(route="fix", output=issues)
    ctx.state["format_issues"] = issues
    return Event(route="ok", output=node_input)


def gate(ctx: Context, node_input) -> Event:
    verdict = node_input or {}
    if verdict.get("decision") == "APPROVE":
        ctx.state["stop_reason"] = "approved"
        return Event(route="publish", output=verdict)
    if ctx.state.get("drafts", 0) >= MAX_DRAFTS:
        ctx.state["stop_reason"] = "max_drafts"
        return Event(route="publish", output=verdict)
    ctx.state["feedback"] = "; ".join(verdict.get("comments", []))
    return Event(route="revise", output=verdict)


def render_report(state: dict) -> str:
    adr = state.get("adr") or {}
    fe = state.get("fe_review") or {}
    devops = state.get("devops_review") or {}
    verdict = state.get("verdict") or {}

    lines = [
        f"# ADR: {adr.get('title', 'Архітектурне рішення')}",
        "",
        "## Контекст",
        str(adr.get("context", "")),
        "",
        "## Розглянуті альтернативи",
    ]
    for opt in adr.get("options", []):
        lines.append(f"### {opt.get('name', '?')}")
        pros = ", ".join(opt.get("pros", []))
        cons = ", ".join(opt.get("cons", []))
        lines.append(f"- **Переваги:** {pros}")
        lines.append(f"- **Недоліки:** {cons}")

    lines += [
        "",
        f"## Прийняте рішення: {adr.get('chosen_option', '?')}",
        str(adr.get("decision", "")),
        "",
        "## Наслідки",
        *[f"- {c}" for c in adr.get("consequences", [])],
        "",
        "## Припущення та відкриті питання",
        *[f"- {a}" for a in adr.get("assumptions", [])],
        "",
        f"## Фронтенд-рев'ю (готовність {fe.get('readiness_score', '?')}/5)",
        "**Ризики UX та стану:**",
        *[f"- {r}" for r in fe.get("ux_and_state_risks", [])],
        "**Рекомендації:**",
        *[f"- {rec}" for rec in fe.get("recommendations", [])],
        "",
        "## DevOps та безпека",
        *[
            f"- **{r['category']}**: {r['description']} → {r['mitigation']}"
            for r in devops.get("risks", [])
        ],
        "",
        "## Рішення техліда",
        f"{verdict.get('decision', '?')} після {state.get('drafts', 0)} чернеток "
        f"(причина зупинки: {state.get('stop_reason', '?')}).",
    ]
    if verdict.get("decision") != "APPROVE" and verdict.get("comments"):
        lines += ["", "Невиконані зауваження:", *[f"- {c}" for c in verdict["comments"]]]
    if state.get("format_issues"):
        lines += ["", "Порушення формату:", *[f"- {i}" for i in state["format_issues"]]]
    if state.get("kb_context"):
        lines += ["", "## Контекст із бази знань (ЛР 2)", str(state["kb_context"])]
    return "\n".join(lines)


def publish(ctx: Context, node_input) -> Event:
    report = render_report(ctx.state.to_dict())
    ctx.state["report"] = report
    return Event(message=report, output=report)


def reject(ctx: Context, node_input) -> Event:
    return Event(message=f"Запит відхилено: {node_input}", output=None)
