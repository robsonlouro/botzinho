from typing import Optional

from app import database
from app.core.context import UserContext


class UserService:
    """Perfil mínimo do usuário, compartilhado entre canais."""

    def ensure_profile(self, context: UserContext, display_name: Optional[str] = None) -> None:
        database.registrar_usuario(context.user_id, display_name)
