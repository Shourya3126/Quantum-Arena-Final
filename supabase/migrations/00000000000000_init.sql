-- =========================
-- EXTENSIONS
-- =========================
create extension if not exists "pgcrypto";

-- =========================
-- ORGANIZATIONS
-- =========================
create table organizations (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  created_at timestamp default now()
);

-- =========================
-- USERS (linked to auth.users)
-- =========================
create table users (
  id uuid primary key references auth.users(id) on delete cascade,
  organization_id uuid references organizations(id),
  role text check (role in ('teacher','admin')) default 'teacher',
  created_at timestamp default now()
);

-- =========================
-- SUBJECTS
-- =========================
create table subjects (
  id uuid primary key default gen_random_uuid(),
  name text not null,
  organization_id uuid references organizations(id),
  created_at timestamp default now()
);

-- =========================
-- TOPICS
-- =========================
create table topics (
  id uuid primary key default gen_random_uuid(),
  subject_id uuid references subjects(id) on delete cascade,
  name text not null,
  weightage int default 1
);

-- =========================
-- SUBTOPICS
-- =========================
create table subtopics (
  id uuid primary key default gen_random_uuid(),
  topic_id uuid references topics(id) on delete cascade,
  name text not null
);

-- =========================
-- QUESTIONS
-- =========================
create table questions (
  id uuid primary key default gen_random_uuid(),

  subject_id uuid references subjects(id),
  topic_id uuid references topics(id),
  subtopic_id uuid references subtopics(id),

  question_text text not null,
  question_type text check (question_type in ('mcq','subjective','numerical')),

  marks int,
  difficulty text check (difficulty in ('easy','medium','hard')),
  bt_level int check (bt_level between 1 and 6),

  created_by uuid references users(id),
  organization_id uuid references organizations(id),

  is_generated boolean default false,
  created_at timestamp default now()
);

-- =========================
-- TAGS
-- =========================
create table tags (
  id uuid primary key default gen_random_uuid(),
  name text unique not null
);

create table question_tags (
  question_id uuid references questions(id) on delete cascade,
  tag_id uuid references tags(id) on delete cascade,
  primary key (question_id, tag_id)
);

-- =========================
-- COURSE OUTCOMES
-- =========================
create table course_outcomes (
  id uuid primary key default gen_random_uuid(),
  subject_id uuid references subjects(id),
  code text,
  description text
);

create table question_outcomes (
  question_id uuid references questions(id) on delete cascade,
  outcome_id uuid references course_outcomes(id) on delete cascade,
  primary key (question_id, outcome_id)
);

-- =========================
-- QUESTION ASSETS
-- =========================
create table question_assets (
  id uuid primary key default gen_random_uuid(),
  question_id uuid references questions(id) on delete cascade,

  asset_type text check (asset_type in ('image','graph','diagram')),
  file_url text,
  generated_code text,

  created_at timestamp default now()
);

-- =========================
-- EXAMS
-- =========================
create table exams (
  id uuid primary key default gen_random_uuid(),
  subject_id uuid references subjects(id),
  organization_id uuid references organizations(id),

  year int,
  exam_type text,
  duration int,

  created_by uuid references users(id),
  created_at timestamp default now()
);

-- =========================
-- EXAM QUESTIONS (PYQ TRACKING)
-- =========================
create table exam_questions (
  id uuid primary key default gen_random_uuid(),
  exam_id uuid references exams(id) on delete cascade,
  question_id uuid references questions(id),

  section text,
  marks int
);

-- =========================
-- INDEXES (IMPORTANT)
-- =========================
create index idx_questions_topic on questions(topic_id);
create index idx_questions_difficulty on questions(difficulty);
create index idx_questions_bt on questions(bt_level);
create index idx_questions_org on questions(organization_id);

-- =========================
-- ENABLE RLS
-- =========================
alter table users enable row level security;
alter table subjects enable row level security;
alter table topics enable row level security;
alter table subtopics enable row level security;
alter table questions enable row level security;
alter table exams enable row level security;
alter table exam_questions enable row level security;

-- =========================
-- HELPER FUNCTION (get org of current user)
-- =========================
create or replace function get_my_org()
returns uuid
language sql
stable
as $$
  select organization_id from users where id = auth.uid()
$$;

-- =========================
-- USERS POLICY
-- =========================
create policy "Users can view themselves"
on users
for select
using (id = auth.uid());

-- =========================
-- SUBJECTS POLICY
-- =========================
create policy "Org access subjects"
on subjects
for all
using (organization_id = get_my_org());

-- =========================
-- TOPICS POLICY
-- =========================
create policy "Org access topics"
on topics
for all
using (
  subject_id in (
    select id from subjects where organization_id = get_my_org()
  )
);

-- =========================
-- SUBTOPICS POLICY
-- =========================
create policy "Org access subtopics"
on subtopics
for all
using (
  topic_id in (
    select t.id from topics t
    join subjects s on t.subject_id = s.id
    where s.organization_id = get_my_org()
  )
);

-- =========================
-- QUESTIONS POLICY
-- =========================
create policy "Org access questions"
on questions
for all
using (organization_id = get_my_org());

create policy "Insert own questions"
on questions
for insert
with check (created_by = auth.uid());

-- =========================
-- EXAMS POLICY
-- =========================
create policy "Org access exams"
on exams
for all
using (organization_id = get_my_org());

-- =========================
-- EXAM QUESTIONS POLICY
-- =========================
create policy "Org access exam_questions"
on exam_questions
for all
using (
  exam_id in (
    select id from exams where organization_id = get_my_org()
  )
);
