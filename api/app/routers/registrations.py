from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.db import SessionDep
from app.models import Event, Registration
from app.schemas import ErrorResponse

router = APIRouter(prefix="/api/events/{event_id}/registrations", tags=["Записи"])


@router.delete(
    "/{user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={
        404: {"model": ErrorResponse, "description": "Мероприятие не найдено или активной записи нет"},
        409: {"model": ErrorResponse, "description": "Мероприятие уже началось (BR-5)"},
    },
    summary="Отменить запись",
)
def cancel_registration(event_id: int, user_id: int, session: SessionDep):
    """BR-5: отменить запись можно только до начала мероприятия.

    Строка регистрации не удаляется: у неё меняется status на 'cancelled',
    поэтому студент может записаться снова (частичный уникальный индекс
    registrations_one_active смотрит только на status = 'active').
    Путь временный: когда появится вход, станет .../registrations/me.
    """
    event = session.get(Event, event_id)
    if event is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Мероприятие не найдено")

    registration = session.scalars(
        select(Registration).where(
            Registration.event_id == event_id,
            Registration.user_id == user_id,
            Registration.status == "active",
        )
    ).first()
    if registration is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Активной записи нет")

    if event.starts_at <= datetime.now(timezone.utc):
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "Мероприятие уже началось — отменить запись нельзя",
        )

    registration.status = "cancelled"
    session.commit()
