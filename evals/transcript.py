"""What happened in one evaluated conversation."""

from dataclasses import dataclass, field
from typing import Any

YES = "yes"


@dataclass
class Turn:
    said: str
    reply: str = ""
    tool_calls: list[dict[str, Any]] = field(default_factory=list)
    carts: list[dict[str, Any]] = field(default_factory=list)
    order: dict[str, Any] | None = None
    has_preview: bool = False
    asked_to_confirm_again: bool = False
    error: str | None = None
    seconds: float = 0
    tokens: int = 0
    models: list[str] = field(default_factory=list)

    @property
    def awaits_yes(self) -> bool:
        return self.has_preview or self.asked_to_confirm_again


@dataclass
class Transcript:
    turns: list[Turn]

    @property
    def order(self) -> dict[str, Any] | None:
        return next((turn.order for turn in self.turns if turn.order), None)

    @property
    def every_item(self) -> list[dict[str, Any]]:
        """Every dish that was ever in the cart or an order."""
        in_carts = [item for turn in self.turns for cart in turn.carts for item in cart["items"]]
        return [*in_carts, *(self.order["items"] if self.order else [])]

    @property
    def model_error(self) -> str | None:
        return next((turn.error for turn in self.turns if turn.error), None)
