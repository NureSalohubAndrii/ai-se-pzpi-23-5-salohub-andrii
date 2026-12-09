REQUEST = (
    "Обрати стратегію розділення серверного стану та локального UI-стану "
    "у клієнтській частині Nom Nom Save."
)

GOOD_ADR = {
    "title": "Розділення серверного і UI-стану",
    "context": "Клієнт Nom Nom Save працює з каталогом закладів із REST API та локальними фільтрами.",
    "options": [
        {
            "name": "TanStack Query + Zustand",
            "pros": ["Чітке розділення серверного кешу і UI-стану", "Автоматична інвалідація"],
            "cons": ["Потрібна дисципліна команди щодо заборони дублювання стану"],
        },
        {
            "name": "Єдиний Redux Toolkit store",
            "pros": ["Одне сховище для всього стану"],
            "cons": ["Надмірний шаблонний код", "Ручна синхронізація кешу"],
        },
    ],
    "chosen_option": "TanStack Query + Zustand",
    "decision": "Обрано TanStack Query + Zustand як єдине джерело правди для серверних і локальних даних.",
    "consequences": [
        "Спрощується синхронізація після мутацій через invalidateQueries.",
        "Потрібен код-рев'ю контроль проти копіювання API-даних у Zustand.",
    ],
    "assumptions": ["REST API повертає стабільні ідентифікатори замовлень."],
}

FE_REVIEW = {
    "readiness_score": 5,
    "ux_and_state_risks": ["Ризик застарілого кешу кошика при паралельному бронюванні."],
    "recommendations": [
        "Використовувати ієрархічні queryKey для каталогу та кошика.",
        "Заборонити виклики сеттерів Zustand усередині queryFn.",
    ],
}

DEVOPS_REVIEW = {
    "risks": [
        {
            "category": "Availability",
            "description": "Повторні запити клієнта при нестабільному з'єднанні збільшують навантаження на Fly.io.",
            "mitigation": "Обмежити retry у TanStack Query і налаштувати staleTime.",
        },
        {
            "category": "Security",
            "description": "Збереження токенів у відкритому UI-стані підвищує ризик XSS-витоку.",
            "mitigation": "Не зберігати секрети й токени у Zustand persist.",
        },
    ]
}

APPROVE = {"decision": "APPROVE", "comments": []}
REVISE = {
    "decision": "REVISE",
    "comments": ["Додай у наслідки обмеження retry та захист від збереження токенів у Zustand."],
}

SOLO_RESULT = {
    "adr": GOOD_ADR,
    "fe_review": FE_REVIEW,
    "devops_review": DEVOPS_REVIEW,
}
