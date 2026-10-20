from typing import List

from app import database
from app.core.context import UserContext


class HabitService:
    """Casos de uso de hábitos compartilhados entre os canais."""

    def create(self, context: UserContext, name: str) -> int:
        return database.criar_habito(context.user_id, name)

    def list_active(self, context: UserContext):
        return database.list_habitos(context.user_id)

    def log(self, context: UserContext, habit_id: int) -> None:
        database.registrar_habito(context.user_id, habit_id)

    def streak(self, context: UserContext, habit_id: int) -> int:
        return database.get_streak(context.user_id, habit_id)

    def weekly_count(self, context: UserContext, habit_id: int) -> int:
        return database.get_registros_semana(context.user_id, habit_id)

    def archive(self, context: UserContext, habit_id: int) -> None:
        database.apagar_habito(context.user_id, habit_id)


class ListService:
    """Casos de uso de listas e itens compartilhados entre os canais."""

    def create(self, context: UserContext, title: str) -> int:
        return database.criar_lista(context.user_id, title)

    def get(self, context: UserContext, title: str):
        return database.get_lista(context.user_id, title)

    def list(self, context: UserContext):
        return database.list_listas(context.user_id)

    def add_items(self, context: UserContext, list_id: int, items: List[str]) -> None:
        for item in items:
            database.add_item_lista(context.user_id, list_id, item)

    def items(self, context: UserContext, list_id: int):
        return database.get_itens_lista(context.user_id, list_id)

    def check_item(self, context: UserContext, item_id: int) -> None:
        database.marcar_item(context.user_id, item_id)

    def delete(self, context: UserContext, list_id: int) -> bool:
        return database.apagar_lista(context.user_id, list_id)
