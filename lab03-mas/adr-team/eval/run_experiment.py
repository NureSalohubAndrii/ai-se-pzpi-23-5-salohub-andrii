import asyncio
import csv
import json
from pathlib import Path

from app.nodes import format_issues, render_report
from run_cli import run_once

HERE = Path(__file__).parent


def metrics(state: dict, result: dict) -> dict:
    adr = state.get("adr") or {}
    fe = state.get("fe_review") or {}
    devops = state.get("devops_review") or {}
    options = adr.get("options") or []
    risks = devops.get("risks") or []
    return {
        "options": len(options),
        "consequences": len(adr.get("consequences") or []),
        "format_issues": len(format_issues(adr)) if adr else None,
        "readiness_score": fe.get("readiness_score"),
        "fe_recommendations": len(fe.get("recommendations") or []),
        "devops_risks": len(risks),
        "risk_categories": len({r["category"] for r in risks if "category" in r}),
        "drafts": state.get("drafts", 1),
        "stop_reason": state.get("stop_reason", "single call"),
        "llm_calls": sum(result["llm_calls"].values()),
        "tokens": sum(result["tokens"].values()),
        "seconds": result["seconds"],
    }


async def experiment(
    team,
    solo,
    requests: list[dict],
    pause: float = 8.0,
    save_reports_dir: Path | None = None,
) -> list[dict]:
    rows: list[dict] = []
    if save_reports_dir is not None:
        save_reports_dir.mkdir(parents=True, exist_ok=True)
    for item in requests:
        for system, agent in (("team", team), ("solo", solo)):
            result = await run_once(agent, item["request"])
            state = result["state"]
            if system == "solo":
                state = {
                    **(state.get("solo") or {}),
                    "drafts": 1,
                    "stop_reason": "single call",
                }
            rows.append({"id": item["id"], "system": system, **metrics(state, result)})
            if save_reports_dir is not None:
                report = state.get("report") or render_report(state)
                (save_reports_dir / f"{item['id']}_{system}.md").write_text(
                    report, encoding="utf-8"
                )
                (save_reports_dir / f"{item['id']}_{system}_trace.json").write_text(
                    json.dumps(result, ensure_ascii=False, indent=2, default=str),
                    encoding="utf-8",
                )
            if pause > 0:
                await asyncio.sleep(pause)
    return rows


def main() -> None:
    from google.adk.models import Gemini
    from google.genai import types

    from app.agent import MODEL, build_workflow
    from app.baseline import build_solo_agent

    model = Gemini(model=MODEL, retry_options=types.HttpRetryOptions(attempts=5))
    requests = json.loads((HERE / "requests.json").read_text(encoding="utf-8"))
    rows = asyncio.run(
        experiment(
            build_workflow(model),
            build_solo_agent(model),
            requests,
            pause=12.0,
            save_reports_dir=Path("runs/experiment"),
        )
    )
    with open(HERE / "results.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    for row in rows:
        print(row)


if __name__ == "__main__":
    main()
