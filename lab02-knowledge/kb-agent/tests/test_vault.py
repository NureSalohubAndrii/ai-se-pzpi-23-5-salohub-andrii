import pytest

from kb.vault import iter_notes, parse_note, resolve_note_path, strip_wikilinks


def test_parse_properties_and_links(vault):
    note = parse_note(vault, vault / "Архітектура" / "Огляд платформи Nom Nom Save.md")
    assert "архітектура" in note.tags
    assert "Nom Nom Save" in note.aliases
    assert "React 19 та TypeScript" in note.links
    assert len(note.content_hash) == 64


def test_strip_wikilinks():
    assert strip_wikilinks("Див. [[React 19|React]] та [[Neon#OLTP]]") == "Див. React та Neon"


def test_iter_notes_skips_hidden_and_templates(vault):
    (vault / ".obsidian").mkdir(exist_ok=True)
    (vault / ".obsidian" / "ignored.md").write_text("# Ignore", encoding="utf-8")
    (vault / "_templates").mkdir(exist_ok=True)
    (vault / "_templates" / "tpl.md").write_text("# Template", encoding="utf-8")
    paths = [n.path for n in iter_notes(vault)]
    assert len(paths) == 6
    assert all(not p.startswith((".", "_")) for p in paths)


def test_resolve_note_path_blocks_traversal_and_absolute(vault):
    with pytest.raises(ValueError):
        resolve_note_path(vault, "../../.ssh/id_rsa")
    with pytest.raises(ValueError):
        resolve_note_path(vault, "/etc/passwd")
