-- reports.sql
-- Read-only reporting queries for the building occupancy system.
-- Both run against the single append-only `events` table — no schema
-- changes needed to add either. New reports = new queries over the same history.
--
-- Assumed schema (from the reader daemon):
--   CREATE TABLE events (
--     id        INTEGER PRIMARY KEY,
--     card_uid  TEXT,
--     name      TEXT,
--     direction TEXT,   -- 'IN' or 'OUT'
--     ts        TEXT    -- ISO timestamp, e.g. 2026-07-10 09:01:00
--   );


-- ---------------------------------------------------------------------------
-- QUERY 1: Who is in the building right now?
-- For each person, find their most recent tap; keep those whose latest is IN.
-- Occupancy is DERIVED from history, not stored in a status column.
-- ---------------------------------------------------------------------------
SELECT e.name, e.ts AS since
FROM events e
JOIN (
  SELECT card_uid, MAX(ts) AS latest
  FROM events
  GROUP BY card_uid
) last
  ON e.card_uid = last.card_uid
 AND e.ts       = last.latest
WHERE e.direction = 'IN'
ORDER BY e.name;


-- ---------------------------------------------------------------------------
-- QUERY 2: Hours in the building this week, per person.
-- LEAD() pairs each IN tap with that person's NEXT tap (its OUT).
-- Each pair is one completed visit; sum the durations per person.
-- An IN with no following tap = person still inside, so it's skipped.
-- This is the query the future "email a daily/weekly Excel" job would run.
-- ---------------------------------------------------------------------------
WITH ordered AS (
  SELECT card_uid, name, direction, ts,
         LEAD(ts) OVER (PARTITION BY card_uid ORDER BY ts) AS next_ts
  FROM events
)
SELECT name,
       ROUND(SUM((julianday(next_ts) - julianday(ts)) * 24), 2) AS hours_this_week
FROM ordered
WHERE direction = 'IN'
  AND next_ts IS NOT NULL
  AND ts >= datetime('now', '-7 days')
GROUP BY name
ORDER BY hours_this_week DESC;
