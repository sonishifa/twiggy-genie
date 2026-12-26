from twiggy.agent.history import recent_context


def turn(number):
    return [
        {"role": "user", "content": f"question {number}"},
        {"role": "assistant", "content": None, "tool_calls": [{"id": str(number)}]},
        {"role": "tool", "tool_call_id": str(number), "content": "long result"},
        {"role": "assistant", "content": f"answer {number}"},
    ]


def test_recent_turns_are_complete_and_older_ones_keep_only_the_words():
    context = recent_context([message for number in range(4) for message in turn(number)])
    assert context[:4] == [turn(0)[0], turn(0)[3], turn(1)[0], turn(1)[3]]
    assert context[4:] == turn(2) + turn(3)


def test_very_old_turns_are_dropped():
    context = recent_context([message for number in range(30) for message in turn(number)])
    assert context[0] == {"role": "user", "content": "question 20"}
