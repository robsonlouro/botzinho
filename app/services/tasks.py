from datetime import datetime
from typing import Optional

from app import database
from app.core.context import UserContext


class TaskService:
    """Casos de uso de tarefas compartilhados por Telegram e pela futura interface Android."""

    def create(
        self,
        context: UserContext,
        description: str,
        category: str = "pessoal",
        due_at: Optional[datetime] = None,
    ) -> int:
        return database.add_tarefa(
            context.user_id,
            description,
            category,
            due_at,
        )

    def list_open(
        self,
        context: UserContext,
        category: Optional[str] = None,
    ):
        return database.list_tarefas(context.user_id, category)

    def complete(self, context: UserContext, task_id: int) -> None:
        database.complete_tarefa(context.user_id, task_id)

    def delete(self, context: UserContext, task_id: int) -> bool:
        return database.delete_tarefa(context.user_id, task_id)
