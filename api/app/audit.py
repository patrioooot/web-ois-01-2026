import json
from typing import Any

import anyio
from sqladmin.audit import AuditBackend, AuditEntry
from sqladmin.authentication import get_current_user_id
from starlette.requests import Request

from app.db import SessionLocal
from app.models import AuditLog


class DatabaseAuditBackend(AuditBackend):
    """Пишет записи журнала админки в таблицу audit_log вместо лога процесса.

    Запись переживает перезапуск, её видно в разделе «Журнал» и можно искать по
    действию, разделу и id объекта. Если действие выполняет не администратор
    (например, событие создано не из админки), user_id остаётся NULL.
    """

    async def log(self, entry: AuditEntry, request: Request) -> None:
        row = AuditLog(
            created_at=entry.timestamp,
            user_id=get_current_user_id(request),
            action=entry.action,
            identity=entry.identity,
            object_pk=entry.pk,
            changes=_json_ready(entry.changes),
        )
        # Движок синхронный: запись в базу уводим в рабочий поток, чтобы не блокировать event loop.
        await anyio.to_thread.run_sync(_insert, row)


def _insert(row: AuditLog) -> None:
    with SessionLocal() as session:
        session.add(row)
        session.commit()


def _json_ready(changes: Any) -> Any:
    """Приводит изменения к виду, который точно сохранится в jsonb."""
    if changes is None:
        return None
    return json.loads(json.dumps(changes, default=str, ensure_ascii=False))


audit_backend = DatabaseAuditBackend()
