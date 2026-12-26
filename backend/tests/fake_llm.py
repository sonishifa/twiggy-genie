from itertools import count

from twiggy.agent.llm import LLMTarget, TextDelta


class FakeLLM:
    """Plays a script with one entry per request.

    An entry is text, an event, an exception to raise, or a list of those.
    """

    _numbers = count(1)

    def __init__(self, script):
        self.target = LLMTarget(provider="fake", model=f"scripted-{next(self._numbers)}")
        self.requests = []
        self.tools = []
        self._script = iter(script)

    async def stream(self, messages, tools):
        self.tools = [tool["function"] for tool in tools]
        self.requests.append([dict(message) for message in messages])
        entry = next(self._script)
        for step in entry if isinstance(entry, list) else [entry]:
            if isinstance(step, Exception):
                raise step
            yield TextDelta(step) if isinstance(step, str) else step
