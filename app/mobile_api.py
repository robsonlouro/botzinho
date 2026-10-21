import hmac
import os
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import BaseModel, Field

from app.core.context import UserContext
from app.services.personal import NoteService
from app.services.tasks import TaskService


router = APIRouter(prefix="/api/v1", tags=["mobile"])
task_service = TaskService()
note_service = NoteService()


class MobileAuth:
    """Autenticação inicial para o app próprio, substituível por login completo."""

    def __init__(self, token: Optional[str] = None, user_id: Optional[int] = None):
        self.token = token if token is not None else os.getenv("MOBILE_API_TOKEN", "")
        raw_user_id = str(user_id) if user_id is not None else os.getenv("MOBILE_USER_ID", "")
        self.user_id = int(raw_user_id) if raw_user_id else None

    def authenticate(self, authorization: Optional[str]) -> UserContext:
        if not self.token or self.user_id is None:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="API móvel não configurada",
            )

        expected = f"Bearer {self.token}"
        if not authorization or not hmac.compare_digest(authorization, expected):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Credenciais inválidas",
                headers={"WWW-Authenticate": "Bearer"},
            )

        return UserContext(user_id=self.user_id, channel="mobile")


def require_mobile_context(
    authorization: Optional[str] = Header(default=None),
) -> UserContext:
    return MobileAuth().authenticate(authorization)


class TaskCreateRequest(BaseModel):
    description: str = Field(min_length=1, max_length=500)
    category: str = Field(default="pessoal", min_length=1, max_length=50)
    due_at: Optional[datetime] = None


class NoteCreateRequest(BaseModel):
    content: str = Field(min_length=1, max_length=1000)
    tags: Optional[str] = Field(default=None, max_length=200)


def serialize_task(task) -> dict:
    return {
        "id": task.id,
        "description": task.descricao,
        "category": task.categoria,
        "status": task.status,
        "due_at": task.prazo.isoformat() if task.prazo else None,
        "created_at": task.criada_em.isoformat() if task.criada_em else None,
    }


def serialize_note(note) -> dict:
    return {
        "id": note.id,
        "content": note.conteudo,
        "tags": note.tags,
        "created_at": note.criada_em.isoformat() if note.criada_em else None,
    }


@router.get("/capabilities")
def capabilities(context: UserContext = Depends(require_mobile_context)):
    return {
        "platforms": ["android", "ios"],
        "available": ["tasks", "notes"],
        "planned": ["reminders", "expenses", "habits", "lists", "companion_state"],
    }


@router.get("/me")
def current_user(context: UserContext = Depends(require_mobile_context)):
    return {"user_id": context.user_id, "channel": context.channel}


@router.get("/tasks")
def list_tasks(context: UserContext = Depends(require_mobile_context)):
    tasks = task_service.list_open(context)
    return {"items": [serialize_task(task) for task in tasks]}


@router.post("/tasks", status_code=status.HTTP_201_CREATED)
def create_task(
    payload: TaskCreateRequest,
    context: UserContext = Depends(require_mobile_context),
):
    task_id = task_service.create(
        context,
        payload.description,
        payload.category,
        payload.due_at,
    )
    return {"id": task_id, "status": "created"}


@router.post("/tasks/{task_id}/complete")
def complete_task(
    task_id: int,
    context: UserContext = Depends(require_mobile_context),
):
    task_service.complete(context, task_id)
    return {"id": task_id, "status": "completed"}


@router.get("/notes")
def list_notes(context: UserContext = Depends(require_mobile_context)):
    notes = note_service.list(context)
    return {"items": [serialize_note(note) for note in notes]}


@router.post("/notes", status_code=status.HTTP_201_CREATED)
def create_note(
    payload: NoteCreateRequest,
    context: UserContext = Depends(require_mobile_context),
):
    note_id = note_service.create(context, payload.content, payload.tags)
    return {"id": note_id, "status": "created"}
