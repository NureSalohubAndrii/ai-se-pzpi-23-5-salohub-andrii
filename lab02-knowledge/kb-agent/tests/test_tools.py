from eval.citations import check_citations
from kb.tools import KnowledgeTools


def test_search_returns_fragments_with_sources(tools):
    result = tools.search_knowledge("TanStack Query єдине джерело правди")
    assert result.startswith("<fragment")
    assert 'source="[[TanStack Query як єдине джерело правди#' in result


def test_threshold_gives_not_found(tools):
    strict = KnowledgeTools(tools.store, tools.vault, max_distance=0.01)
    assert strict.search_knowledge("рецепт борщу").startswith("NOT_FOUND")


def test_read_note_and_errors(tools):
    assert 'path="База даних/PostgreSQL та хмарна СКБД Neon.md"' in tools.read_note(
        "PostgreSQL та хмарна СКБД Neon"
    )
    assert tools.read_note("Неіснуюча").startswith("NOT_FOUND")
    assert tools.read_note("../../.ssh/id_rsa").startswith("ERROR")


def test_citations_validator():
    obs = ['<fragment source="[[PostgreSQL та хмарна СКБД Neon#Роль]]">...</fragment>']
    ok = check_citations("Використовується Neon [[PostgreSQL та хмарна СКБД Neon#Роль]].", obs)
    assert ok["grounded"] is True
    bad = check_citations("Вигадане джерело [[FakeNote#Sec]].", obs)
    assert bad["grounded"] is False
    assert bad["invalid"] == ["FakeNote#Sec"]
