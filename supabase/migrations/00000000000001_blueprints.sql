-- 00000000000001_blueprints.sql
-- parsed_documents
create table parsed_documents (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid references organizations(id),
  uploaded_by uuid references users(id),
  
  file_name text not null,
  file_type text check (file_type in ('pdf','text')),
  raw_text text,
  
  extracted_data jsonb not null,
  confidence_score numeric(4,2),
  field_confidences jsonb,
  
  status text check (status in ('pending','parsed','reviewed','failed')) default 'pending',
  reviewed_by uuid references users(id),
  reviewed_at timestamp,
  
  created_at timestamp default now()
);

create index idx_parsed_docs_org on parsed_documents(organization_id);
alter table parsed_documents enable row level security;
create policy "Org access parsed_documents" on parsed_documents for all
  using (organization_id = get_my_org());

-- exam_blueprints
create table exam_blueprints (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid references organizations(id),
  subject_id uuid references subjects(id),
  created_by uuid references users(id),
  
  source_document_id uuid references parsed_documents(id),
  
  name text not null,
  blueprint_data jsonb not null,
  
  total_marks int not null,
  total_questions int not null,
  duration_minutes int,
  
  difficulty_distribution jsonb,
  type_distribution jsonb,
  
  or_question_logic jsonb,
  section_config jsonb,
  
  status text check (status in ('draft','finalized','archived')) default 'draft',
  version int default 1,
  
  created_at timestamp default now(),
  updated_at timestamp default now()
);

create index idx_blueprints_org on exam_blueprints(organization_id);
alter table exam_blueprints enable row level security;
create policy "Org access exam_blueprints" on exam_blueprints for all
  using (organization_id = get_my_org());

-- subtopic_priorities
create table subtopic_priorities (
  id uuid primary key default gen_random_uuid(),
  blueprint_id uuid references exam_blueprints(id) on delete cascade,
  subtopic_id uuid references subtopics(id),
  topic_id uuid references topics(id),
  
  priority_weight numeric(4,2) default 1.0,
  sort_order int default 0,
  
  min_questions int default 0,
  max_questions int,
  
  unique(blueprint_id, subtopic_id)
);

create index idx_subtopic_priorities_blueprint on subtopic_priorities(blueprint_id);
alter table subtopic_priorities enable row level security;
create policy "Org access subtopic_priorities" on subtopic_priorities for all
  using (blueprint_id in (select id from exam_blueprints where organization_id = get_my_org()));

-- blueprint_constraints
create table blueprint_constraints (
  id uuid primary key default gen_random_uuid(),
  blueprint_id uuid references exam_blueprints(id) on delete cascade,
  
  constraint_type text check (constraint_type in ('must_include','must_exclude','prefer','avoid')),
  target_type text check (target_type in ('topic','subtopic','tag','question')),
  target_id uuid not null,
  
  reason text,
  
  unique(blueprint_id, target_type, target_id)
);

create index idx_blueprint_constraints_blueprint on blueprint_constraints(blueprint_id);
alter table blueprint_constraints enable row level security;
create policy "Org access blueprint_constraints" on blueprint_constraints for all
  using (blueprint_id in (select id from exam_blueprints where organization_id = get_my_org()));

-- Modify existing tables 
alter table questions add column times_asked int default 0;
