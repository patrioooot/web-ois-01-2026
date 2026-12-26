"""seats notify trigger

Уведомления в канал seats теперь шлёт триггер в БД, а не код API:
сообщение уходит в той же транзакции, что и изменение, и срабатывает
при любом способе менять данные: API, админка, psql, сиды, миграции.

Revision ID: b7e4c1a90f2d
Revises: 7222c5e25ea9
Create Date: 2026-11-29 12:00:00.000000

"""
from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = 'b7e4c1a90f2d'
down_revision: Union[str, Sequence[str], None] = '7222c5e25ea9'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


NOTIFY_FUNCTION = """
CREATE OR REPLACE FUNCTION notify_seats() RETURNS trigger
LANGUAGE plpgsql
AS $$
DECLARE
    v_event_id bigint;
    v_status   text;
    v_capacity integer;
    v_free     integer;
BEGIN
    -- изменилась запись — берём её мероприятие, изменилось мероприятие — его id
    IF TG_TABLE_NAME = 'registrations' THEN
        v_event_id := COALESCE(NEW.event_id, OLD.event_id);
    ELSE
        v_event_id := COALESCE(NEW.id, OLD.id);
    END IF;

    -- состояние считаем по самим строкам: AFTER-триггер видит уже изменённые данные
    SELECT e.status,
           e.capacity,
           e.capacity - (SELECT count(*) FROM registrations r
                          WHERE r.event_id = e.id AND r.status = 'active')
      INTO v_status, v_capacity, v_free
      FROM events e
     WHERE e.id = v_event_id;

    IF NOT FOUND THEN
        -- мероприятия уже нет (удалено вместе с записями) — сообщать не о чём
        RETURN NULL;
    END IF;

    -- сообщение то же, что раньше строил notify_seats в API,
    -- плюс status и capacity; у неопубликованного мест нет
    PERFORM pg_notify('seats', json_build_object(
        'event_id', v_event_id,
        'free_seats', CASE WHEN v_status = 'published' THEN v_free ELSE 0 END,
        'capacity', v_capacity,
        'status', v_status
    )::text);
    RETURN NULL;
END;
$$;
"""


def upgrade() -> None:
    """Триггеры на записи и на мероприятия."""
    op.execute(NOTIFY_FUNCTION)

    # запись/отмена/удаление записи меняют число свободных мест
    op.execute(
        """
        CREATE TRIGGER registrations_notify_seats
        AFTER INSERT OR UPDATE OF status OR DELETE ON registrations
        FOR EACH ROW EXECUTE FUNCTION notify_seats()
        """
    )

    # мероприятие сразу опубликованным (в админке так можно) — оно появляется в потоке
    op.execute(
        """
        CREATE TRIGGER events_notify_seats_insert
        AFTER INSERT ON events
        FOR EACH ROW
        WHEN (NEW.status = 'published')
        EXECUTE FUNCTION notify_seats()
        """
    )

    # лимит или статус мероприятия; сообщаем только про те,
    # что были или стали опубликованы: черновики в потоке не участвуют
    op.execute(
        """
        CREATE TRIGGER events_notify_seats_update
        AFTER UPDATE OF capacity, status ON events
        FOR EACH ROW
        WHEN (OLD.status = 'published' OR NEW.status = 'published')
        EXECUTE FUNCTION notify_seats()
        """
    )


def downgrade() -> None:
    """Снимаем триггеры и функцию."""
    op.execute("DROP TRIGGER IF EXISTS events_notify_seats_update ON events")
    op.execute("DROP TRIGGER IF EXISTS events_notify_seats_insert ON events")
    op.execute("DROP TRIGGER IF EXISTS registrations_notify_seats ON registrations")
    op.execute("DROP FUNCTION IF EXISTS notify_seats()")
