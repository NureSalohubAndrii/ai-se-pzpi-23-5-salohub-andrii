from app.nodes import as_text, format_issues, render_report
from tests.fixtures import APPROVE, DEVOPS_REVIEW, FE_REVIEW, GOOD_ADR


def test_format_issues_accepts_valid_adr():
    assert format_issues(GOOD_ADR) == []


def test_format_issues_catches_invalid_adr_invariants():
    bad = {
        "title": "   ",
        "context": "Контекст",
        "options": [
            {"name": "Варіант A", "pros": ["Швидко"], "cons": []},
            {"name": "варіант a", "pros": [], "cons": ["Дорого"]},
        ],
        "chosen_option": "Неіснуючий варіант",
        "decision": "Обрано щось інше",
        "consequences": ["Лише один наслідок"],
    }
    issues = format_issues(bad)
    assert any("title" in i for i in issues)
    assert any("Дублювання" in i for i in issues)
    assert any("pros" in i for i in issues)
    assert any("cons" in i for i in issues)
    assert any("відсутній серед назв" in i for i in issues)
    assert any("consequences" in i for i in issues)


def test_render_report_includes_all_sections():
    report = render_report(
        {
            "adr": GOOD_ADR,
            "fe_review": FE_REVIEW,
            "devops_review": DEVOPS_REVIEW,
            "verdict": APPROVE,
            "drafts": 1,
            "stop_reason": "approved",
        }
    )
    assert "# ADR: Розділення серверного і UI-стану" in report
    assert "## Розглянуті альтернативи" in report
    assert "## Фронтенд-рев'ю (готовність 5/5)" in report
    assert "## DevOps та безпека" in report
    assert "APPROVE після 1 чернеток (причина зупинки: approved)." in report


def test_as_text_handles_plain_and_empty_inputs():
    assert as_text("hello") == "hello"
    assert as_text(None) == ""
