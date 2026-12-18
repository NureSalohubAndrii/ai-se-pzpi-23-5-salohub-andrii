import sqlite3

import pytest

from workbench.storage import HistoryStore


def test_history_store_crud_and_summary(tmp_path):
    store = HistoryStore(tmp_path / "history.db")
    r1 = store.add("ask", "Що таке ADR-001?", "Відповідь", llm_calls=2, tokens=500, seconds=1.5)
    r2 = store.add(
        "team",
        "Кешування каталогу",
        "Звіт ADR",
        llm_calls=4,
        tokens=3500,
        seconds=6.5,
        stop_reason="approved",
        details={"drafts": 1},
    )
    store.add("ask", "Друге питання", "Відповідь 2", llm_calls=2, tokens=400, seconds=1.0)

    store.rate(r1, 1)
    store.rate(r2, 0)
    store.mark_saved(r2, "/vault/Inbox/ADR-002.md")

    row = store.get(r2)
    assert row is not None
    assert row["stop_reason"] == "approved"
    assert row["saved_path"] == "/vault/Inbox/ADR-002.md"

    items = store.list(limit=10)
    assert len(items) == 3

    summary = store.summary()
    assert summary["runs"] == 3
    assert summary["tokens"] == 4400
    assert summary["saved"] == 1
    assert summary["positive_share"] == pytest.approx(0.5)
    assert summary["avg_seconds"] == pytest.approx(3.0)


def test_history_store_check_constraints(tmp_path):
    store = HistoryStore(tmp_path / "history.db")
    with pytest.raises(sqlite3.IntegrityError):
        store.add("invalid_kind", "x", "y", 1, 10, 0.1)

    run_id = store.add("ask", "q", "a", 1, 10, 0.1)
    with pytest.raises(sqlite3.IntegrityError):
        store.rate(run_id, 5)
