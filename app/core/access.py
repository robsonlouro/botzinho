import os
from typing import Iterable, Optional


class AccessPolicy:
    """Controla acesso por identificador externo de canal (ID do Telegram, número do WhatsApp).

    Fechado por padrão: sem a lista configurada, ninguém é atendido. Assim, um deploy esquecido não vira
    um bot aberto que gasta a chave da OpenAI de quem o publicou."""

    def __init__(self, allowed_ids: Optional[Iterable[int]] = None):
        self._allowed_ids = frozenset(allowed_ids or ())

    @classmethod
    def from_environment(cls, variable_name: str):
        raw = os.getenv(variable_name, "")
        ids = {int("".join(c for c in value if c.isdigit())) for value in raw.split(",")
               if any(c.isdigit() for c in value)}
        return cls(ids)

    @property
    def configured(self) -> bool:
        return bool(self._allowed_ids)

    def allows(self, external_user_id: int) -> bool:
        return external_user_id in self._allowed_ids
