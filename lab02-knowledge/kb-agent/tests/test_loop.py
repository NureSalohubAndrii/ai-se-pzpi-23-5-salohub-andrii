from agent.loop import run_agent


def scripted(decisions):
    queue = iter(decisions)
    return lambda goal, observations, step, max_steps: next(queue)


def test_search_read_finish(tools):
    decide = scripted(
        [
            {"action": "search_knowledge", "arguments": {"query": "Neon PostgreSQL OLTP"}},
            {
                "action": "read_note",
                "arguments": {"path": "База даних/PostgreSQL та хмарна СКБД Neon.md"},
            },
            {
                "action": "finish",
                "arguments": {
                    "answer": "Nom Nom Save працює на PostgreSQL у Neon [[PostgreSQL та хмарна СКБД Neon]]."
                },
            },
        ]
    )
    state = run_agent("Яка БД використовується?", tools, decide=decide)
    assert state.stop_reason == "finish" and state.llm_calls == 3
    assert state.observations[0].startswith("<fragment")
    assert state.observations[1].startswith("<note")


def test_rejected_action_becomes_observation(tools):
    decide = scripted(
        [
            {"action": "delete_note", "arguments": {"path": "DevOps/Розгортання клієнта на Vercel.md"}},
            {"action": "finish", "arguments": {"answer": "ok"}},
        ]
    )
    state = run_agent("Тест", tools, decide=decide)
    assert state.observations[0].startswith("ERROR: unknown action")
    assert (tools.vault / "DevOps" / "Розгортання клієнта на Vercel.md").exists()


def test_max_steps(tools):
    def endless(*_args):
        return {"action": "search_knowledge", "arguments": {"query": "Vercel"}}

    state = run_agent("Цикл", tools, decide=endless, max_steps=3)
    assert state.stop_reason == "max_steps" and state.step == 3
