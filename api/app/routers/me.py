from fastapi import APIRouter
from sqlalchemy import select

from app.auth import CurrentUser
from app.db import SessionDep
from app.models import Event, Registration, Room
from app.schemas import ErrorResponse, MyRegistration

router = APIRouter(prefix="/api/me", tags=["Мои записи"])

UNAUTHORIZED = {401: {"model": ErrorResponse, "description": "Не выполнен вход"}}


@router.get(
    "/registrations",
    response_model=list[MyRegistration],
    responses=UNAUTHORIZED,
    summary="Мои записи",
)
def my_registrations(user: CurrentUser, session: SessionDep):
    """Активные записи текущего пользователя — по возрастанию времени начала.

    Один SQL-запрос: registrations → events → rooms. Число запросов не зависит от
    количества записей: название и аудитория приходят тем же SELECT, а не ленивой
    подгрузкой связи у каждой строки (это было бы 1 + N).
    """
    rows = session.execute(
        select(Event.id, Event.title, Event.starts_at, Room.name)
        .join(Registration, Registration.event_id == Event.id)
        .join(Room, Room.id == Event.room_id)
        .where(Registration.user_id == user.id, Registration.status == "active")
        .order_by(Event.starts_at)
    ).all()
    return [
        MyRegistration(event_id=event_id, title=title, starts_at=starts_at, room=room)
        for event_id, title, starts_at, room in rows
    ]
