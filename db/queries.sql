-- Запросы к демо-данным из db/seed.sql. Запуск: make psql, затем \i /db/queries.sql

-- 1. Клубы и число их опубликованных мероприятий.
-- LEFT JOIN сохраняет клубы без опубликованных мероприятий (у них 0),
-- а условие на статус стоит в ON, а не в WHERE: иначе фильтр по статусу
-- отбросил бы и сами клубы. Сортировка — по числу опубликованных, по убыванию.
SELECT c.name,
       count(e.id) AS published
FROM clubs c
         LEFT JOIN events e ON e.club_id = c.id AND e.status = 'published'
GROUP BY c.id, c.name
ORDER BY published DESC, c.name;

-- 2. Организаторы и клубы, которые они ведут: клубы одной строкой через запятую,
-- по алфавиту. string_agg склеивает названия клубов одного организатора;
-- ORDER BY внутри string_agg задаёт алфавитный порядок, ORDER BY в конце — порядок строк.
SELECT u.full_name,
       string_agg(c.name, ', ' ORDER BY c.name) AS clubs
FROM club_organizers co
         JOIN users u ON u.id = co.user_id
         JOIN clubs c ON c.id = co.club_id
GROUP BY u.id, u.full_name
ORDER BY u.full_name;

-- 3. Активные студенты: пользователи с двумя и больше активными записями.
-- WHERE оставляет только активные записи, HAVING — только тех, у кого их не меньше двух.
SELECT u.full_name,
       count(*) AS count
FROM registrations r
         JOIN users u ON u.id = r.user_id
WHERE r.status = 'active'
GROUP BY u.id, u.full_name
HAVING count(*) >= 2
ORDER BY count DESC, u.full_name;

-- 4. Загрузка аудиторий в ноябре 2026: сколько часов каждая занята мероприятиями
-- на модерации (pending) и опубликованными (published); отменённые (cancelled) не считаются.
-- LEFT JOIN сохраняет аудитории без мероприятий — у них будет 0.00.
-- Время мероприятия обрезается границами ноября (на случай, если оно заходит за край месяца),
-- разность двух timestamptz — интервал, extract(epoch FROM ...) переводит его в секунды,
-- делим на 3600 и округляем до двух знаков.
SELECT r.name,
       round(COALESCE(SUM(extract(epoch FROM
               least(e.ends_at, timestamptz '2026-12-01 00:00+07')
                   - greatest(e.starts_at, timestamptz '2026-11-01 00:00+07')
               )), 0) / 3600, 2) AS hours
FROM rooms r
         LEFT JOIN events e
                   ON e.room_id = r.id
                       AND e.status IN ('pending', 'published')
                       AND e.starts_at < timestamptz '2026-12-01 00:00+07'
                       AND e.ends_at > timestamptz '2026-11-01 00:00+07'
GROUP BY r.id, r.name
ORDER BY hours DESC, r.name;

-- 5. Мероприятия с тегом «IT» по времени начала.
-- Идём от тега через связующую таблицу event_tags к мероприятиям; тег ищем по названию.
SELECT e.title,
       e.starts_at
FROM tags t
         JOIN event_tags et ON et.tag_id = t.id
         JOIN events e ON e.id = et.event_id
WHERE t.name = 'IT'
ORDER BY e.starts_at;
