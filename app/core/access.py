import os
from typing import Iterable, Optional


class AccessPolicy:
    """Controla acesso por identificador externo de canal."""

    def __init__(self, allowed_ids: Optional[Iterable[int]] = None):
        self._allowed_ids = None if allowed_ids is None else frozenset(allowed_ids)

    @classmethod
    def from_environment(cls, variable_name: str):
        raw = os.getenv(variable_name, "").strip()
        if not raw:
            # Compatibilidade: sem allowlist configurada, mantém o comportamento atual.
            return cls()
        ids = {int(value.strip()) for value in raw.split(",") if value.strip()}
        return cls(ids)

    def allows(self, external_user_id: int) -> bool:
        return self._allowed_ids is None or external_user_id in self._allowed_ids
