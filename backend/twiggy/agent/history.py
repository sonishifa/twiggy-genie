from twiggy.agent.llm import Message

TURNS_IN_FULL = 2
TURNS_REMEMBERED = 10


def recent_context(messages: list[Message]) -> list[Message]:
    """Keep recent turns whole and only the words of older ones, to save tokens."""
    turns: list[list[Message]] = []
    for message in messages:
        if message["role"] == "user" or not turns:
            turns.append([])
        turns[-1].append(message)
    older, latest = turns[-TURNS_REMEMBERED:-TURNS_IN_FULL], turns[-TURNS_IN_FULL:]
    spoken = [message for turn in older for message in turn if _is_spoken(message)]
    return spoken + [message for turn in latest for message in turn]


def _is_spoken(message: Message) -> bool:
    return message["role"] in {"user", "assistant"} and "tool_calls" not in message
