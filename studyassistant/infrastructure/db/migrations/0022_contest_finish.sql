-- A student may finish a contest or mock exam before the time is up
-- (see application/school/contests.py, ContestService.finish). Their answers
-- are then final and exam mode lets them go; results still wait for the end.
-- An entry not finished when the contest ends counts as "time_up" (worked out
-- when read, so nothing has to run at the end).
ALTER TABLE contest_entries ADD COLUMN finished_at REAL;
ALTER TABLE contest_entries ADD COLUMN finish_reason TEXT CHECK (finish_reason IN ('submitted', 'time_up'));
