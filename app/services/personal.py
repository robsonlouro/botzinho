from datetime import datetime
from typing import Optional

from app import database
from app.core.context import UserContext


class ExpenseService:
    """Casos de uso de gastos compartilhados entre os canais."""

    def create(
        self,
        context: UserContext,
        description: str,
        amount: float,
        category: str,
        spent_at: Optional[datetime] = None,
    ) -> None:
        database.add_gasto(
            context.user_id,
            description,
            amount,
            category,
            spent_at,
        )

    def list(
        self,
        context: UserContext,
        start_at: Optional[datetime] = None,
        end_at: Optional[datetime] = None,
    ):
        return database.list_gastos(context.user_id, start_at, end_at)


class ReminderService:
    """Casos de uso de lembretes compartilhados entre os canais."""

    def create(
        self,
        context: UserContext,
        description: str,
        scheduled_at: datetime,
        recurring: bool = False,
        frequency: Optional[str] = None,
    ) -> int:
        return database.add_lembrete(
            context.user_id,
            description,
            scheduled_at,
            recurring,
            frequency,
        )

    def list_active(self, context: UserContext):
        return database.list_lembretes(context.user_id)


class NoteService:
    """Casos de uso de notas compartilhados entre os canais."""

    def create(
        self,
        context: UserContext,
        content: str,
        tags: Optional[str] = None,
    ) -> int:
        return database.add_nota(context.user_id, content, tags)

    def list(self, context: UserContext, tag: Optional[str] = None):
        return database.list_notas(context.user_id, tag)
