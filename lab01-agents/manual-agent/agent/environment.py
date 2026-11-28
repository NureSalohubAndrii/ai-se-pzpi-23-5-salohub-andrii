"""Середовище агента: перевірені відомості про архітектурні концепції гібридних OLTP/OLAP-систем.

Детермінований код без LLM.
Джерела фактів:
- M. Kleppmann, "Designing Data-Intensive Applications" (O'Reilly, 2017);
- R. Kimball & M. Ross, "The Data Warehouse Toolkit", 3rd ed. (Wiley, 2013);
- M. Stonebraker et al., "The End of an Architectural Era" (VLDB, 2007);
- M. Raasveldt & H. Mühleisen, "DuckDB: an Embeddable Analytical Database" (ACM SIGMOD, 2019).
"""

CONCEPTS: dict[str, dict[str, str]] = {
    "oltp": {
        "contour": "transactional",
        "description": (
            "OLTP (Online Transaction Processing): режим обробки великої кількості коротких "
            "атомарних транзакцій читання та запису з низькою затримкою (мілісекунди) і суворими "
            "гарантіями ACID. Типово обслуговує операційні запити за первинним ключем або індексом "
            "із доступом до невеликої кількості рядків."
        ),
    },
    "olap": {
        "contour": "analytical",
        "description": (
            "OLAP (Online Analytical Processing): режим виконання складних агрегаційних і "
            "багатовимірних запитів над великими обсягами історичних даних (сотні тисяч і мільйони "
            "записів). Характеризується переважно операціями читання та скануванням обмеженої "
            "підмножини стовпців."
        ),
    },
    "htap": {
        "contour": "integration",
        "description": (
            "HTAP (Hybrid Transactional/Analytical Processing): гібридна архітектура, що поєднує "
            "операційну (OLTP) і аналітичну (OLAP) обробку без тривалого нічного пакетного ETL. "
            "Дозволяє отримувати свіжу аналітику без деградації швидкодії транзакційного контуру."
        ),
    },
    "row-storage": {
        "contour": "transactional",
        "description": (
            "Рядкове зберігання (Row-Oriented Storage): фізичне розміщення всіх атрибутів одного "
            "кортежу послідовно на диску або сторінці пам'яті. Оптимальне для точкових OLTP-операцій "
            "вставки, оновлення та читання цілих записів, але неефективне при повному скануванні "
            "окремих стовпців."
        ),
    },
    "columnar-storage": {
        "contour": "analytical",
        "description": (
            "Колоночне зберігання (Column-Oriented Storage): фізичне зберігання значень кожного "
            "стовпця окремо та послідовно. Значно зменшує обсяг дискового вводу-виводу для "
            "аналітичних агрегацій і забезпечує високий коефіцієнт стиснення однорідних даних."
        ),
    },
    "star-schema": {
        "contour": "analytical",
        "description": (
            "Схема «зірка» (Star Schema): модель багатовимірного сховища даних за Р. Кімболлом, "
            "де центральна таблиця фактів із числовими метриками з'єднана зовнішніми ключами з "
            "денормалізованими таблицями вимірів. Спрощує аналітичні SQL-запити та зменшує кількість "
            "операцій з'єднання (JOIN)."
        ),
    },
    "cdc": {
        "contour": "integration",
        "description": (
            "CDC (Change Data Capture): механізм відстеження та асинхронної передачі змін даних "
            "(вставок, оновлень, видалень) з операційної OLTP-бази до аналітичного сховища або "
            "інших систем, зазвичай через журнал транзакцій (WAL) чи подієвий буфер без блокування "
            "основних транзакцій."
        ),
    },
    "vectorized-execution": {
        "contour": "analytical",
        "description": (
            "Векторизоване виконання запитів (Vectorized Query Execution): підхід, за якого оператори "
            "СУБД обробляють дані не по одному рядку, а пакетами (векторами) значень одного стовпця, "
            "що вміщуються в кеш процесора CPU. Зменшує накладні витрати інтерпретації та дозволяє "
            "використовувати SIMD-інструкції."
        ),
    },
}

CONTOURS: set[str] = {"transactional", "analytical", "integration"}

NOT_FOUND = "NOT_FOUND"


def normalize_name(name: str) -> str:
    """Зводить 'Star Schema', 'star_schema', ' STAR-SCHEMA ' до ключа 'star-schema'."""
    return name.strip().lower().replace(" ", "-").replace("_", "-")


def lookup_architecture_concept(name: str) -> str:
    """Return verified information about one hybrid OLTP/OLAP architecture concept.

    Use it when the user asks about a specific database or analytical architecture
    concept such as oltp, olap, htap, row-storage, columnar-storage, star-schema,
    cdc, or vectorized-execution.

    Args:
        name: Identifier of the concept, for example "oltp", "star-schema", or "cdc".

    Returns:
        "<id> [contour=<contour>]: <description>" or a line starting with NOT_FOUND.
    """
    key = normalize_name(name)
    if key not in CONCEPTS:
        return f"{NOT_FOUND}: no verified information about '{name}'."
    entry = CONCEPTS[key]
    return f"{key} [contour={entry['contour']}]: {entry['description']}"


def list_concepts_by_contour(contour: str) -> str:
    """Return identifiers of architecture concepts belonging to a specific architectural contour.

    Use it when the user asks which concepts belong to the transactional, analytical,
    or integration contour of a hybrid OLTP/OLAP system.

    Args:
        contour: Architectural contour name: "transactional", "analytical", or "integration".

    Returns:
        "<contour>: <comma-separated concept ids>" or a line starting with NOT_FOUND.
    """
    key = normalize_name(contour)
    if key not in CONTOURS:
        valid = ", ".join(sorted(CONTOURS))
        return f"{NOT_FOUND}: unknown contour '{contour}'. Valid contours: {valid}."
    matches = sorted(cid for cid, entry in CONCEPTS.items() if entry["contour"] == key)
    return f"{key}: {', '.join(matches)}"


def list_architecture_concepts() -> str:
    """Return identifiers of all hybrid OLTP/OLAP architecture concepts known to the environment."""
    return ", ".join(sorted(CONCEPTS))
