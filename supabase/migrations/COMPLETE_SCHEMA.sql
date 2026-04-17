-- ===========================================================================
-- QARENA: Complete Database Schema (Supabase / PostgreSQL)
-- Run this entire script once in the Supabase SQL Editor on a fresh project.
-- ===========================================================================


-- ===========================================================================
-- EXTENSIONS
-- ===========================================================================
create extension if not exists "pgcrypto";


-- ===========================================================================
-- DOMAIN 1: USERS & ORGANIZATIONS
-- ===========================================================================

create table organizations (
  id         uuid primary key default gen_random_uuid(),
  name       text not null,
  created_at timestamptz default now()
);

create table users (
  id              uuid primary key references auth.users(id) on delete cascade,
  organization_id uuid references organizations(id),
  role            text check (role in ('teacher', 'admin')) default 'teacher',
  created_at      timestamptz default now()
);


-- ===========================================================================
-- HELPER FUNCTION (must come after users, before RLS policies)
-- ===========================================================================
create or replace function get_my_org()
returns uuid
language sql
stable
as $$
  select organization_id from users where id = auth.uid()
$$;


-- ===========================================================================
-- DOMAIN 2: TAXONOMY & QUESTION BANK
-- ===========================================================================

create table subjects (
  id              uuid primary key default gen_random_uuid(),
  organization_id uuid references organizations(id),
  name            text not null,
  created_at      timestamptz default now()
);

create table topics (
  id         uuid primary key default gen_random_uuid(),
  subject_id uuid references subjects(id) on delete cascade,
  name       text not null,
  weightage  int default 1
);

create table subtopics (
  id       uuid primary key default gen_random_uuid(),
  topic_id uuid references topics(id) on delete cascade,
  name     text not null
  -- Note: priority_weight is intentionally NOT here.
  --       It lives in subtopic_priorities (per blueprint), not globally.
);

create table questions (
  id              uuid primary key default gen_random_uuid(),

  organization_id uuid references organizations(id),
  subject_id      uuid references subjects(id),
  topic_id        uuid references topics(id),
  subtopic_id     uuid references subtopics(id),
  created_by      uuid references users(id),

  question_text   text not null,
  question_type   text check (question_type in ('mcq', 'subjective', 'numerical')),
  difficulty      text check (difficulty in ('easy', 'medium', 'hard')),
  bt_level        int  check (bt_level between 1 and 6),
  marks           int,

  is_generated    boolean default false,
  times_asked     int     default 0,

  -- Phase 7: per-question selection metadata
  metadata        jsonb   default '{}'::jsonb,
  -- Phase 8: teacher feedback quality score (base = 100, penalized by bad ratings)
  quality_score   float   not null default 100.0,

  created_at      timestamptz default now()
);

-- Tags (org-scoped)
create table tags (
  id              uuid primary key default gen_random_uuid(),
  organization_id uuid references organizations(id),
  name            text not null,
  constraint tags_name_org_key unique (name, organization_id)
);

create table question_tags (
  question_id uuid references questions(id) on delete cascade,
  tag_id      uuid references tags(id)      on delete cascade,
  primary key (question_id, tag_id)
);

-- Course Outcomes (CO mapping)
create table course_outcomes (
  id          uuid primary key default gen_random_uuid(),
  subject_id  uuid references subjects(id),
  code        text,
  description text
);

create table question_outcomes (
  question_id uuid references questions(id)       on delete cascade,
  outcome_id  uuid references course_outcomes(id) on delete cascade,
  primary key (question_id, outcome_id)
);

-- Question Assets (images, graphs, diagrams)
create table question_assets (
  id              uuid primary key default gen_random_uuid(),
  question_id     uuid references questions(id) on delete cascade,
  asset_type      text check (asset_type in ('image', 'graph', 'diagram')),
  file_url        text,
  generated_code  text,
  created_at      timestamptz default now()
);


-- ===========================================================================
-- DOMAIN 3: PARSING & BLUEPRINT ENGINE
-- ===========================================================================

create table parsed_documents (
  id              uuid primary key default gen_random_uuid(),
  organization_id uuid references organizations(id),
  uploaded_by     uuid references users(id),
  reviewed_by     uuid references users(id),

  file_name        text not null,
  file_type        text check (file_type in ('pdf', 'text')),
  raw_text         text,

  extracted_data   jsonb not null default '{}'::jsonb,
  field_confidences jsonb,
  confidence_score  numeric(4, 2),

  status           text check (status in ('pending', 'parsed', 'reviewed', 'failed')) default 'pending',
  reviewed_at      timestamptz,

  created_at       timestamptz default now()
);

create table exam_blueprints (
  id                 uuid primary key default gen_random_uuid(),
  organization_id    uuid references organizations(id),
  subject_id         uuid references subjects(id),
  created_by         uuid references users(id),
  source_document_id uuid references parsed_documents(id),

  name               text not null,
  blueprint_data     jsonb not null,

  total_marks        int not null,
  total_questions    int not null,
  duration_minutes   int,

  difficulty_distribution jsonb,
  type_distribution       jsonb,
  or_question_logic       jsonb,
  section_config          jsonb,

  status   text check (status in ('draft', 'finalized', 'archived')) default 'draft',
  version  int default 1,

  created_at timestamptz default now(),
  updated_at timestamptz default now()
);

create table subtopic_priorities (
  id           uuid primary key default gen_random_uuid(),
  blueprint_id uuid references exam_blueprints(id) on delete cascade,
  subtopic_id  uuid references subtopics(id),
  topic_id     uuid references topics(id),

  priority_weight numeric(4, 2) default 1.0,
  sort_order      int default 0,
  min_questions   int default 0,
  max_questions   int,

  unique (blueprint_id, subtopic_id)
);

create table blueprint_constraints (
  id           uuid primary key default gen_random_uuid(),
  blueprint_id uuid references exam_blueprints(id) on delete cascade,

  constraint_type text check (constraint_type in ('must_include', 'must_exclude', 'prefer', 'avoid')),
  target_type     text check (target_type in ('topic', 'subtopic', 'tag', 'question')),
  target_id       uuid not null,
  reason          text,

  unique (blueprint_id, target_type, target_id)
);


-- ===========================================================================
-- DOMAIN 4: GENERATED EXAMS (the real exam assembly table)
-- ===========================================================================

create table generated_exams (
  id              uuid primary key default gen_random_uuid(),
  organization_id uuid references organizations(id) not null,
  blueprint_id    uuid references exam_blueprints(id) not null,
  created_by      uuid references users(id),

  -- Format: [{ section_id: "sec_a", questions: [{ id: "uuid", selection_score: 12.5, is_ai_replaced: false }] }]
  sections        jsonb not null,

  status          text check (status in ('draft', 'finalized', 'archived')) default 'draft',
  created_at      timestamptz default now()
);


-- ===========================================================================
-- DOMAIN 5: TEACHER FEEDBACK & CALIBRATION
-- ===========================================================================

create table question_feedback (
  id          uuid primary key default gen_random_uuid(),
  question_id uuid references questions(id) not null,
  user_id     uuid references users(id),

  rating      integer not null check (rating >= 1 and rating <= 5),
  issue_flag  text    check (issue_flag in ('ambiguous', 'too_hard', 'too_easy', 'incorrect', 'unclear')),

  created_at  timestamptz default now(),

  -- One vote per user per question
  unique (question_id, user_id)
);


-- ===========================================================================
-- INDEXES
-- ===========================================================================

-- Questions
create index idx_questions_topic        on questions(topic_id);
create index idx_questions_difficulty   on questions(difficulty);
create index idx_questions_bt           on questions(bt_level);
create index idx_questions_org          on questions(organization_id);
create index idx_questions_is_generated on questions(is_generated);
create index idx_questions_quality      on questions(quality_score);

-- Blueprint engine
create index idx_parsed_docs_org                  on parsed_documents(organization_id);
create index idx_blueprints_org                   on exam_blueprints(organization_id);
create index idx_subtopic_priorities_blueprint    on subtopic_priorities(blueprint_id);
create index idx_blueprint_constraints_blueprint  on blueprint_constraints(blueprint_id);

-- Generated exams
create index idx_generated_exams_org       on generated_exams(organization_id);
create index idx_generated_exams_blueprint on generated_exams(blueprint_id);

-- Feedback
create index idx_question_feedback_q on question_feedback(question_id);


-- ===========================================================================
-- ENABLE ROW LEVEL SECURITY
-- ===========================================================================

alter table organizations       enable row level security;
alter table users               enable row level security;
alter table subjects            enable row level security;
alter table topics              enable row level security;
alter table subtopics           enable row level security;
alter table questions           enable row level security;
alter table tags                enable row level security;
alter table question_tags       enable row level security;
alter table course_outcomes     enable row level security;
alter table question_outcomes   enable row level security;
alter table question_assets     enable row level security;
alter table parsed_documents    enable row level security;
alter table exam_blueprints     enable row level security;
alter table subtopic_priorities enable row level security;
alter table blueprint_constraints enable row level security;
alter table generated_exams     enable row level security;
alter table question_feedback   enable row level security;


-- ===========================================================================
-- RLS POLICIES
-- ===========================================================================

-- organizations: members can read their own org
create policy "Read own organization"
  on organizations for select
  using (id = get_my_org());

-- users: can only see themselves
create policy "Users can view themselves"
  on users for select
  using (id = auth.uid());

create policy "Users can insert themselves"
  on users for insert
  with check (id = auth.uid());

create policy "Users can update themselves"
  on users for update
  using (id = auth.uid());

-- subjects
create policy "Org access subjects"
  on subjects for all
  using (organization_id = get_my_org());

-- topics
create policy "Org access topics"
  on topics for all
  using (
    subject_id in (
      select id from subjects where organization_id = get_my_org()
    )
  );

-- subtopics
create policy "Org access subtopics"
  on subtopics for all
  using (
    topic_id in (
      select t.id from topics t
      join subjects s on t.subject_id = s.id
      where s.organization_id = get_my_org()
    )
  );

-- questions (two policies: read/update by org, insert allows AI-generated rows)
create policy "Org access questions"
  on questions for all
  using (organization_id = get_my_org());

create policy "Insert own or AI questions"
  on questions for insert
  with check (
    created_by = auth.uid()   -- human-created
    or is_generated = true    -- AI-generated (created_by is null)
  );

-- tags (org-scoped; allow nulls for legacy / seed data)
create policy "Org access tags"
  on tags for all
  using (organization_id = get_my_org() or organization_id is null);

-- question_tags
create policy "Org access question_tags"
  on question_tags for all
  using (
    question_id in (
      select id from questions where organization_id = get_my_org()
    )
  );

-- course_outcomes
create policy "Org access course_outcomes"
  on course_outcomes for all
  using (
    subject_id in (
      select id from subjects where organization_id = get_my_org()
    )
  );

-- question_outcomes
create policy "Org access question_outcomes"
  on question_outcomes for all
  using (
    question_id in (
      select id from questions where organization_id = get_my_org()
    )
  );

-- question_assets
create policy "Org access question_assets"
  on question_assets for all
  using (
    question_id in (
      select id from questions where organization_id = get_my_org()
    )
  );

-- parsed_documents
create policy "Org access parsed_documents"
  on parsed_documents for all
  using (organization_id = get_my_org());

-- exam_blueprints
create policy "Org access exam_blueprints"
  on exam_blueprints for all
  using (organization_id = get_my_org());

-- subtopic_priorities
create policy "Org access subtopic_priorities"
  on subtopic_priorities for all
  using (
    blueprint_id in (
      select id from exam_blueprints where organization_id = get_my_org()
    )
  );

-- blueprint_constraints
create policy "Org access blueprint_constraints"
  on blueprint_constraints for all
  using (
    blueprint_id in (
      select id from exam_blueprints where organization_id = get_my_org()
    )
  );

-- generated_exams
create policy "Org access generated_exams"
  on generated_exams for all
  using (organization_id = get_my_org());

-- question_feedback
create policy "Org access question_feedback"
  on question_feedback for all
  using (
    question_id in (
      select id from questions where organization_id = get_my_org()
    )
  );
