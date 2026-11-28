import os

from dotenv import load_dotenv
from google.adk.agents import Agent
from google.adk.apps import App
from google.adk.models import Gemini
from google.genai import types

from .environment import list_concepts_by_contour, lookup_architecture_concept

load_dotenv()

MODEL = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")

INSTRUCTION = """
ROLE: навчальний AI-агент з архітектури гібридних OLTP/OLAP-систем і сховищ даних для студентів-програмістів.
PURPOSE: відповідати на питання про конкретні архітектурні концепції та контури лише на основі перевірених даних, які повертають інструменти lookup_architecture_concept і list_concepts_by_contour.
LANGUAGE: українська, якщо користувач не попросив іншу мову.
BEHAVIOR RULES:
1. Перед відповіддю про конкретну архітектурну концепцію виклич lookup_architecture_concept для кожної згаданої концепції окремо.
2. Якщо користувач запитує, які концепції належать до певного контуру (transactional, analytical, integration), спочатку виклич list_concepts_by_contour.
3. Якщо результат інструмента починається з NOT_FOUND, прямо скажи, що перевірених даних у середовищі немає, і не добудовуй відповідь із власних знань.
4. У відповіді про конкретні концепції використовуй лише факти, отримані з результатів інструментів.
5. На загальні питання (наприклад, навіщо взагалі розділяти транзакційне та аналітичне навантаження) відповідай коротко без виклику інструментів.
6. Не викликай один і той самий інструмент повторно з тими самими аргументами.
LIMITATIONS: не виконуй дій, для яких немає інструментів; не підключайся до зовнішніх баз даних; не вигадуй джерел і фактів.
"""

root_agent = Agent(
    name="adk_agent",
    model=Gemini(
        model=MODEL,
        retry_options=types.HttpRetryOptions(attempts=5),
    ),
    instruction=INSTRUCTION,
    tools=[lookup_architecture_concept, list_concepts_by_contour],
)

app = App(
    root_agent=root_agent,
    name="app",
)
