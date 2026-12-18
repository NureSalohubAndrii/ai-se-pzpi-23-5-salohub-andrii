from pathlib import Path
import re

import pandas as pd
import streamlit as st

from workbench.service import WorkbenchService, build_service

MAX_TEAM_RUNS = 10
NODE_LABELS = {
    "intake": "Перевірка запиту",
    "retrieve_context": "Пошук правил та ADR у базі знань",
    "architect": "Архітектор готує чернетку ADR",
    "format_check": "Перевірка структури ADR",
    "frontend_reviewer": "Фронтенд-інженер (React / TS / TanStack)",
    "devops_reviewer": "DevOps та безпека (Fly.io / Vercel / Neon)",
    "reviews": "Збирання рецензій",
    "tech_lead": "Техлід ухвалює рішення",
    "gate": "Шлюз контролю якості",
    "publish": "Формування фінального звіту",
    "reject": "Запит відхилено",
}

st.set_page_config(
    page_title="Робоче місце архітектора — Nom Nom Save",
    page_icon="🏛️",
    layout="wide",
)


@st.cache_resource
def cached_service() -> WorkbenchService:
    return build_service()


def get_service() -> WorkbenchService | None:
    if "service" in st.session_state:
        return st.session_state["service"]
    try:
        return cached_service()
    except Exception as exc:
        st.error(f"Не вдалося запустити сервіс: {exc}")
        st.info(
            "Перевірте .env (GEMINI_API_KEY, OBSIDIAN_VAULT, CHROMA_PATH) "
            "і переконайтеся, що індекс бази знань побудовано: uv run python -m kb.indexer"
        )
        return None


service = get_service()
if service is None:
    st.stop()

state = st.session_state
state.setdefault("messages", [])
state.setdefault("team_runs", 0)
state.setdefault("saved_runs", {})

tab_ask, tab_team, tab_history = st.tabs(
    ["Питання до бази знань", "Команда агентів", "Історія і метрики"]
)

with tab_ask:
    st.caption(
        "Поставте питання про архітектуру, чинні ADR, клієнтський стек, БД або DevOps проєкту Nom Nom Save."
    )
    for message in state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    question = st.chat_input("Запитайте про архітектуру, правила та ADR проєкту Nom Nom Save")
    if question:
        state.messages.append({"role": "user", "content": question})
        with st.status("Агент шукає в базі знань…", expanded=False) as status:
            def log(event: dict) -> None:
                if event["author"] != "user" and event["text"]:
                    status.write(f"{event['author']}: {event['text'][:80]}")

            answer = service.ask(question, on_event=log)
            status.update(label="Відповідь готова", state="complete")

        sources = "\n".join(f"- [{s['label']}]({s['url']})" for s in answer.sources)
        content = answer.linked_text + (
            f"\n\n**Фрагменти, знайдені агентом:**\n{sources}" if sources else ""
        )
        if answer.invalid_citations:
            content += (
                "\n\n:warning: Посилання без підтвердження: "
                + ", ".join(answer.invalid_citations)
            )
        state.messages.append({"role": "assistant", "content": content})
        st.rerun()

with tab_team:
    existing_adrs = service.list_adrs()
    next_id = service.next_adr_id()

    with st.expander(
        f"Наявні ADR у базі знань ({len(existing_adrs)}) · Наступний номер: {next_id}",
        expanded=True,
    ):
        if existing_adrs:
            for item in existing_adrs:
                meta = " · ".join(
                    part for part in [item["folder"], item["status"], item["updated"]] if part
                )
                suffix = f" — `{meta}`" if meta else ""
                clean_title = re.sub(
                    rf"^{re.escape(item['adr_id'])}\s*[:—-]?\s*", "", item["title"]
                ) or item["title"]
                st.markdown(f"- **{item['adr_id']}**: [{clean_title}]({item['url']}){suffix}")
        else:
            st.caption("У базі знань ще немає зафіксованих ADR.")

    with st.form("team_form"):
        request = st.text_area(
            "Опис архітектурної задачі",
            height=120,
            placeholder=(
                "Наприклад: Обрати стратегію кешування каталогу закладів та інвалідації "
                "після бронювання боксів у клієнтській частині Nom Nom Save."
            ),
        )
        submitted = st.form_submit_button(
            f"Підготувати {next_id}",
            disabled=state.team_runs >= MAX_TEAM_RUNS,
        )

    if state.team_runs >= MAX_TEAM_RUNS:
        st.warning(
            f"Досягнуто ліміту запусків команди за сесію ({MAX_TEAM_RUNS}). "
            "Перезавантажте сторінку для нової сесії."
        )

    if submitted:
        if not request.strip():
            st.warning("Введіть опис архітектурної задачі перед запуском команди.")
        else:
            state.team_runs += 1
            with st.status("Команда архітекторів працює…", expanded=True) as status:
                def show(event: dict) -> None:
                    base = event["node"].split("@")[0]
                    if base in NODE_LABELS:
                        route = f" → {event['route']}" if event["route"] else ""
                        status.write(f"{NODE_LABELS[base]}{route}")

                state.last_run = service.run_team(request.strip(), on_event=show)
                status.update(label="Готово", state="complete", expanded=False)

    run = state.get("last_run")
    if run:
        cols = st.columns(4)
        cols[0].metric("Чернеток", run.result.state.get("drafts", "—"))
        cols[1].metric("Викликів LLM", sum(run.result.llm_calls.values()))
        cols[2].metric("Токенів", run.result.tokens)
        cols[3].metric("Час, с", run.result.seconds)

        st.markdown(run.report)

        if run.madr:
            with st.expander(f"Попередній перегляд MADR ({run.madr_filename})", expanded=False):
                st.code(run.madr, language="markdown")

        c1, c2 = st.columns(2)
        c1.download_button(
            "Завантажити звіт (.md)",
            run.report,
            file_name=f"{run.adr_id.lower()}-report.md",
            mime="text/markdown",
            help="Повний звіт із рецензіями фронтенду, DevOps та вердиктом техліда.",
        )
        if run.madr:
            c2.download_button(
                f"Завантажити {run.adr_id} (MADR .md)",
                run.madr,
                file_name=run.madr_filename,
                mime="text/markdown",
                help=f"Файл стандарту MADR ({run.madr_filename}) для передачі в docs/adr/.",
            )

            st.subheader("Перевірка людиною (Human-in-the-Loop)")
            saved_info = state.saved_runs.get(run.run_id)
            reviewer = st.text_input("Ваше ім'я (рецензент) *", disabled=bool(saved_info))
            confirmed = st.checkbox(
                "Я перевірив контекст, альтернативи, ризики та рішення ADR",
                disabled=bool(saved_info),
            )
            can_save = bool(confirmed and reviewer.strip()) and not saved_info
            if not saved_info and not can_save:
                st.caption(
                    "Введіть ім'я рецензента та поставте прапорець підтвердження, "
                    "щоб зберегти ADR у папку Inbox сховища Obsidian."
                )
            if st.button("Зберегти в Obsidian (Inbox)", disabled=not can_save):
                path = service.save_adr(run, reviewer)
                state.saved_runs[run.run_id] = {
                    "name": path.name,
                    "url": service.obsidian_url(f"Inbox/{path.name}"),
                }
                st.rerun()
            if saved_info:
                st.success(
                    f"Збережено: [{saved_info['name']}]({saved_info['url']}). "
                    "Щоб новий ADR з'явився у пошуку БЗ, запустіть: `uv run python -m kb.indexer`"
                )

        st.caption("Оцініть якість результату:")
        rating = st.feedback("thumbs", key=f"rate_{run.run_id}")
        if rating is not None:
            service.rate(run.run_id, positive=bool(rating))

with tab_history:
    summary = service.history.summary()
    cols = st.columns(5)
    cols[0].metric("Запусків", summary["runs"] or 0)
    cols[1].metric("Сер. викликів LLM", round(summary["avg_calls"] or 0, 1))
    cols[2].metric("Сер. час, с", round(summary["avg_seconds"] or 0, 1))
    share = summary["positive_share"]
    cols[3].metric("Позитивних оцінок", "—" if share is None else f"{share:.0%}")
    cols[4].metric("Збережено в БЗ", summary["saved"] or 0)

    rows = service.history.list()
    if rows:
        frame = pd.DataFrame(rows)

        def _format_saved_path(val: object) -> str:
            if pd.isna(val) or not val:
                return "—"
            p = Path(str(val))
            if service.vault:
                try:
                    return p.resolve().relative_to(service.vault.resolve()).as_posix()
                except ValueError:
                    pass
            return p.name

        display = frame.copy()
        display["rating"] = display["rating"].map({1: "👍", 0: "👎"}).fillna("—")
        display["stop_reason"] = display["stop_reason"].replace("", "—").fillna("—")
        display["saved_path"] = display["saved_path"].map(_format_saved_path)
        display = display.rename(
            columns={
                "id": "ID",
                "kind": "Тип",
                "created": "Дата й час",
                "input": "Запит",
                "llm_calls": "Викликів LLM",
                "tokens": "Токени",
                "seconds": "Час, с",
                "stop_reason": "Статус",
                "rating": "Оцінка",
                "saved_path": "Збережено в БЗ",
            }
        )
        st.dataframe(display, hide_index=True)
        st.download_button(
            "Експорт CSV",
            frame.to_csv(index=False),
            file_name="runs.csv",
            mime="text/csv",
        )
    else:
        st.caption("Запусків ще немає.")

with st.sidebar:
    st.header("Робоче місце архітектора")
    st.caption("Проєкт: Nom Nom Save")
    st.caption("Етап ЖЦ ПЗ: 3. Проєктування")
    st.metric("Запусків команди в сесії", f"{state.team_runs} / {MAX_TEAM_RUNS}")
    st.metric("Наступний номер ADR", service.next_adr_id())
    st.caption(f"Сховище Obsidian: {service.vault_name or 'не налаштовано'}")
