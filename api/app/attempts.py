from datetime import datetime, timedelta, timezone
from math import ceil

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import LoginAttempt

MAX_ATTEMPTS = 5                    # не больше 5 неудачных попыток
WINDOW = timedelta(minutes=15)      # за последние 15 минут


def normalize_email(email: str) -> str:
    return email.strip().lower()


def retry_after_minutes(session: Session, email: str) -> int | None:
    """Сколько минут осталось ждать; None — лимит ещё не исчерпан.

    Считаются неудачные попытки этого email за последние 15 минут. Если их уже
    MAX_ATTEMPTS или больше, следующая попытка запрещена до тех пор, пока из окна
    не выйдет столько старых попыток, чтобы их осталось MAX_ATTEMPTS - 1.
    """
    now = datetime.now(timezone.utc)
    stamps = session.scalars(
        select(LoginAttempt.attempted_at)
        .where(LoginAttempt.email == email, LoginAttempt.attempted_at > now - WINDOW)
        .order_by(LoginAttempt.attempted_at)
    ).all()
    if len(stamps) < MAX_ATTEMPTS:
        return None
    release = stamps[len(stamps) - MAX_ATTEMPTS] + WINDOW
    return max(1, ceil((release - now).total_seconds() / 60))


def record_failure(session: Session, email: str) -> None:
    session.add(LoginAttempt(email=email))
    session.commit()
