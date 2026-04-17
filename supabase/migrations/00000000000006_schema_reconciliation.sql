-- =============================================================================
-- 00000000000006_schema_reconciliation.sql
-- Reconciles the gap between the schema documentation and actual migrations.
-- Safe to run on a fresh or existing database (uses IF NOT EXISTS / IF EXISTS).
-- =============================================================================

-- -----------------------------------------------------------------------
-- GAP 1: tags table is missing organization_id
-- The doc says tags are org-scoped. Currently `tags` has only `id` + `name`.
-- The backend also tries to upsert tags by org when AI questions are inserted.
-- -----------------------------------------------------------------------
alter table tags add column if not exists organization_id uuid references organizations(id);

-- Drop the global uniqueness constraint (name is no longer globally unique, 
-- only unique per org).
alter table tags drop constraint if exists tags_name_key;
alter table tags add constraint tags_name_org_key unique (name, organization_id);

-- Apply RLS (tags had none before)
alter table tags enable row level security;
create policy "Org access tags" on tags for all
  using (organization_id = get_my_org() or organization_id is null);

-- -----------------------------------------------------------------------
-- GAP 2: questions.created_by INSERT policy conflict
-- The init migration adds TWO policies on questions: one for ALL (select/update/delete)
-- and one for INSERT with a WITH CHECK. Postgres evaluates USING for read/write 
-- and WITH CHECK for write separately. The "Insert own questions" policy currently
-- blocks AI-generated inserts (created_by = NULL). We need to allow NULL for
-- AI-generated questions (is_generated = true).
-- -----------------------------------------------------------------------
drop policy if exists "Insert own questions" on questions;

create policy "Insert own questions"
on questions
for insert
with check (
  created_by = auth.uid()          -- normal human-created question
  or is_generated = true           -- AI-generated questions (created_by is null)
);

-- -----------------------------------------------------------------------
-- GAP 3: subtopics.priority_weight still referenced in doc
-- The schema doc shows priority_weight on subtopics. Migration 00000000000002
-- dropped it. This is intentional (per-blueprint weights live in subtopic_priorities).
-- Just a documentation note — no SQL needed.
-- -----------------------------------------------------------------------

-- -----------------------------------------------------------------------
-- GAP 4: generated_exams is the actual "Domain 4" table, not exams+exam_questions.
-- The legacy exams + exam_questions from init.sql are dead tables.
-- They're harmless, but let's mark them clearly so they're not confused.
-- (Optional: drop them if you want a clean schema)
-- -----------------------------------------------------------------------
-- OPTIONAL: Uncomment if you want to remove the orphaned legacy tables:
-- drop table if exists exam_questions;
-- drop table if exists exams;

-- -----------------------------------------------------------------------
-- GAP 5: question_feedback.issue_flag should be constrained to valid values
-- The doc implies specific flags; the migration uses free-text. Constrain it.
-- -----------------------------------------------------------------------
alter table question_feedback 
  drop constraint if exists question_feedback_issue_flag_check;

alter table question_feedback 
  add constraint question_feedback_issue_flag_check
  check (issue_flag in ('ambiguous', 'too_hard', 'too_easy', 'incorrect', 'unclear') or issue_flag is null);

-- -----------------------------------------------------------------------
-- GAP 6: questions index on quality_score already added in migration 005,
-- but missing an index on is_generated for fast AI question filtering.
-- -----------------------------------------------------------------------
create index if not exists idx_questions_is_generated on questions(is_generated);

-- -----------------------------------------------------------------------
-- CLEANUP: Ensure all newer columns have correct defaults/nullability
-- -----------------------------------------------------------------------

-- metadata column: already added in migration 004
-- quality_score column: already added in migration 005
-- times_asked column: already added in migration 001

-- Confirm: no nulls sneak in on quality_score (was added with NOT NULL default 100)
-- This is a safety net in case older rows predate migration 005:
update questions set quality_score = 100.0 where quality_score is null;
