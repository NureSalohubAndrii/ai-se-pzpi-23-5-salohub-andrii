from pathlib import Path

from streamlit.testing.v1 import AppTest

from tests.fixtures import REQUEST

APP_FILE = str(Path(__file__).resolve().parents[1] / "streamlit_app.py")


def start(service) -> AppTest:
    at = AppTest.from_file(APP_FILE, default_timeout=60)
    at.session_state["service"] = service
    return at.run()


def test_three_tabs_and_existing_adrs_displayed(service):
    at = start(service)
    assert not at.exception
    assert [t.label for t in at.tabs] == [
        "Питання до бази знань",
        "Команда агентів",
        "Історія і метрики",
    ]
    assert any("ADR-001" in md.value for md in at.markdown)


def test_chat_answer_with_verified_obsidian_sources(service):
    at = start(service)
    at.chat_input[0].set_value("Як розділено серверний та UI-стан?").run()
    assert not at.exception
    assistant = [m for m in at.chat_message if m.name == "assistant"]
    text = assistant[-1].markdown[0].value
    assert "obsidian://open?vault=kb-vault&file=" in text
    assert "Фрагменти, знайдені агентом" in text


def test_team_run_madr_and_human_in_the_loop_approval(service):
    at = start(service)
    at.text_area[0].input(REQUEST)
    at.button[0].click().run()
    assert not at.exception
    assert any("Прийняте рішення" in md.value for md in at.markdown)

    save = next(b for b in at.button if b.label == "Зберегти в Obsidian (Inbox)")
    assert save.disabled

    at.text_input[0].input("Салогуб")
    at.checkbox[0].check().run()
    save = next(b for b in at.button if b.label == "Зберегти в Obsidian (Inbox)")
    assert not save.disabled
    save.click().run()

    assert not at.exception
    assert any("Збережено" in s.value for s in at.success)
    assert any("obsidian://open?vault=kb-vault&file=Inbox/" in s.value for s in at.success)
    assert list((service.vault / "Inbox").glob("*.md"))
    # Both main button and sidebar immediately reflect the next ADR number, and save is idempotent
    assert at.button[0].label == "Підготувати ADR-003"
    save_after = next(b for b in at.button if b.label == "Зберегти в Obsidian (Inbox)")
    assert save_after.disabled


def test_empty_team_request_shows_warning_without_consuming_quota(service):
    at = start(service)
    at.button[0].click().run()
    assert not at.exception
    assert any("Введіть опис" in w.value for w in at.warning)
    assert at.session_state["team_runs"] == 0


def test_session_run_limit_disables_submit_button(service):
    at = AppTest.from_file(APP_FILE, default_timeout=60)
    at.session_state["service"] = service
    at.session_state["team_runs"] = 10
    at.run()
    assert not at.exception
    assert at.button[0].disabled
    assert any("ліміту" in w.value for w in at.warning)


def test_missing_configuration_is_reported_gracefully(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("OBSIDIAN_VAULT", raising=False)
    monkeypatch.setattr("dotenv.load_dotenv", lambda *args, **kwargs: False)
    at = AppTest.from_file(APP_FILE, default_timeout=60).run()
    assert not at.exception
    assert "Не вдалося запустити сервіс" in at.error[0].value
