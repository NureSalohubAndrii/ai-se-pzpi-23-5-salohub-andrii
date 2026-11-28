from agent.loop import run_agent


def scripted(decisions):
    queue = iter(decisions)

    def decide(goal, observations, step, max_steps):
        return next(queue)

    return decide


def test_lookup_then_finish():
    decide = scripted(
        [
            {
                "action": "lookup_architecture_concept",
                "arguments": {"name": "cdc"},
                "decision_summary": "Потрібні перевірені дані про CDC.",
            },
            {
                "action": "finish",
                "arguments": {"answer": "CDC асинхронно передає зміни з OLTP в OLAP."},
                "decision_summary": "Даних достатньо.",
            },
        ]
    )
    state = run_agent("Що таке CDC?", decide=decide)
    assert state.stop_reason == "finish"
    assert state.llm_calls == 2
    assert state.observations[0].startswith("cdc [contour=integration]:")


def test_two_actions_then_finish():
    decide = scripted(
        [
            {
                "action": "list_concepts_by_contour",
                "arguments": {"contour": "integration"},
                "decision_summary": "Потрібен перелік концепцій інтеграційного контуру.",
            },
            {
                "action": "lookup_architecture_concept",
                "arguments": {"name": "htap"},
                "decision_summary": "Потрібен опис HTAP.",
            },
            {
                "action": "finish",
                "arguments": {"answer": "Інтеграційний контур включає CDC та HTAP."},
                "decision_summary": "Усі дані зібрано.",
            },
        ]
    )
    state = run_agent("Концепції інтеграційного контуру та HTAP", decide=decide)
    assert state.stop_reason == "finish"
    assert state.step == 3
    assert "cdc" in state.observations[0]
    assert state.observations[1].startswith("htap [contour=integration]:")


def test_stops_at_max_steps():
    def endless(goal, observations, step, max_steps):
        return {"action": "lookup_architecture_concept", "arguments": {"name": "oltp"}}

    state = run_agent("Зациклитися", decide=endless, max_steps=3, max_llm_calls=10)
    assert state.stop_reason == "max_steps"
    assert state.step == 3
    assert state.llm_calls == 3


def test_stops_at_max_llm_calls():
    def endless(goal, observations, step, max_steps):
        return {"action": "lookup_architecture_concept", "arguments": {"name": "olap"}}

    state = run_agent("Ліміт викликів LLM", decide=endless, max_steps=6, max_llm_calls=2)
    assert state.stop_reason == "max_llm_calls"
    assert state.llm_calls == 2
    assert state.step == 2


def test_invalid_action_becomes_observation():
    decide = scripted(
        [
            {"action": "rm_rf", "arguments": {}},
            {"action": "finish", "arguments": {"answer": "ok"}},
        ]
    )
    state = run_agent("Тест відхилення дії", decide=decide)
    assert state.observations[0].startswith("ERROR: unknown action")
    assert state.stop_reason == "finish"
