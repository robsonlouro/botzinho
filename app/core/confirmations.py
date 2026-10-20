from typing import Any, Optional

from app.core.context import UserContext


class ConfirmationStore:
    """Estado curto de confirmações, separado por usuário e canal."""

    def __init__(self) -> None:
        self._pending: dict[str, dict[str, Any]] = {}

    def set(self, context: UserContext, action: str, data: dict[str, Any]) -> None:
        self._pending[context.key()] = {"action": action, "data": data}

    def pop(self, context: UserContext) -> Optional[dict[str, Any]]:
        return self._pending.pop(context.key(), None)

    def has(self, context: UserContext) -> bool:
        return context.key() in self._pending

    def clear(self, context: UserContext) -> None:
        self._pending.pop(context.key(), None)
