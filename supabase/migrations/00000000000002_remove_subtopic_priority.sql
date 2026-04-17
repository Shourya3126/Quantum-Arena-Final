-- 00000000000002_remove_subtopic_priority.sql
-- Remove priority_weight from the global subtopics table,
-- as priorities are dynamically managed per blueprint in subtopic_priorities.
alter table subtopics drop column if exists priority_weight;
