-- 00000000000005_feedback.sql

create table question_feedback (
  id uuid primary key default gen_random_uuid(),
  question_id uuid references questions(id) not null,
  user_id uuid references users(id),
  
  rating integer check (rating >= 1 and rating <= 5) not null,
  issue_flag text, -- e.g., 'ambiguous', 'too_hard', 'incorrect'
  
  created_at timestamptz default now(),
  
  -- Prevent overwhelming a question with duplicated votes by the same user quickly
  unique(question_id, user_id) 
);

create index idx_question_feedback_q on question_feedback(question_id);

alter table question_feedback enable row level security;

create policy "Org access question_feedback" on question_feedback for all
  using (
    question_id in (
      select id from questions where organization_id = get_my_org()
    )
  );

-- To keep selection deterministic and fast without complex joins,
-- we add a quality_score cache column strictly derived from feedback.
-- Base quality is 100.
alter table questions add column quality_score float not null default 100.0;
create index idx_questions_quality on questions(quality_score);
