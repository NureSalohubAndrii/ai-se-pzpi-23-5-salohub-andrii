import pytest

from tests.fixtures import APPROVE, DEVOPS_REVIEW, FE_REVIEW, GOOD_ADR
from workbench.exporters import (
    list_existing_adrs,
    madr_filename,
    next_adr_number,
    save_to_vault,
    slugify,
    to_madr,
    to_vault_note,
)


def test_list_existing_adrs_and_next_number(vault):
    adrs = list_existing_adrs(vault)
    assert len(adrs) == 1
    assert adrs[0]["adr_id"] == "ADR-001"
    assert adrs[0]["folder"] == "Архітектура"
    assert next_adr_number(vault) == 2


def test_next_adr_number_empty_vault(tmp_path):
    assert list_existing_adrs(tmp_path) == []
    assert next_adr_number(tmp_path) == 1


def test_to_madr_contains_standard_sections_and_number():
    madr = to_madr(
        adr=GOOD_ADR,
        adr_number=2,
        fe_review=FE_REVIEW,
        devops_review=DEVOPS_REVIEW,
        verdict=APPROVE,
        drafts=1,
        stop_reason="approved",
    )
    assert "aliases: [ADR-002]" in madr
    assert "# ADR-002: Кешування каталогу боксів та інвалідація після бронювання" in madr
    assert "## Context and Problem Statement" in madr
    assert "## Considered Options" in madr
    assert "## Decision Outcome" in madr
    assert "### Consequences" in madr
    assert "### Pros and Cons of the Options" in madr
    assert "Good, because" in madr and "Bad, because" in madr
    assert "### Frontend Review (Readiness: 5/5)" in madr
    assert "### DevOps and Security Review" in madr
    assert "**APPROVE**" in madr
    assert madr_filename(2, GOOD_ADR["title"]).startswith("ADR-002-")


def test_save_to_vault_only_inbox_no_overwrite_and_blocks_traversal(vault):
    madr = to_madr(GOOD_ADR, adr_number=2)
    note = to_vault_note(GOOD_ADR, 2, madr, run_id="abc123", reviewer="Салогуб")
    assert 'approved_by: "Салогуб"' in note
    assert "status: accepted" in note

    first = save_to_vault(vault, note, "ADR-002 — Кешування")
    second = save_to_vault(vault, note, "ADR-002 — Кешування")
    assert first.parent.name == "Inbox"
    assert second.parent.name == "Inbox"
    assert first != second
    assert second.name.endswith("(2).md")

    with pytest.raises(ValueError, match="outside the vault"):
        save_to_vault(vault, note, "evil", folder="../outside")


def test_slugify_handles_punctuation_and_empty():
    assert slugify("ADR: Test/File? <>") == "ADR TestFile"
    assert slugify("///") == "adr"
