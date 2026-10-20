from dataclasses import dataclass
from typing import Optional


@dataclass(frozen=True)
class UserContext:
    """Identidade estável do usuário dentro de qualquer canal."""

    user_id: int
    channel: str
    display_name: Optional[str] = None
    external_user_id: Optional[str] = None

    def key(self) -> str:
        """Chave usada para memória e estado temporário por usuário/canal."""
        return f"{self.channel}:{self.user_id}"
