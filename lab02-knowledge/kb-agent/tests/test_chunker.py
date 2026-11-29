from kb.chunker import chunk_note, split_sections
from kb.vault import Note


def test_split_sections_respects_headings_and_code_blocks():
    body = "# Назва\nВступ.\n\n## Розділ 1\n```python\n# не заголовок\n```\nТекст.\n\n## Розділ 2\nДругий."
    sections = split_sections(body)
    headings = [h for h, _ in sections]
    assert headings == ["Назва", "Назва > Розділ 1", "Назва > Розділ 2"]


def test_chunk_note_includes_context_and_strips_wikilinks():
    note = Note(
        path="Архітектура/Тест.md",
        title="Тест",
        body="# Тест\n## Секція\nВикористовує [[Zustand|Сховище]].",
        tags=["архітектура"],
    )
    chunks = chunk_note(note, max_chars=500)
    assert len(chunks) == 1
    assert chunks[0].id == "Архітектура/Тест.md::0"
    assert "Нотатка: Тест" in chunks[0].embed_text
    assert "Теги: архітектура" in chunks[0].embed_text
    assert "[[" not in chunks[0].embed_text
    assert "Сховище" in chunks[0].embed_text
