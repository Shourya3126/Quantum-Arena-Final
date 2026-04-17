-- 00000000000003_exams.sql

create table generated_exams (
  id uuid primary key default gen_random_uuid(),
  organization_id uuid references organizations(id) not null,
  blueprint_id uuid references exam_blueprints(id) not null,
  created_by uuid references users(id),
  
  -- The layout of the exam. 
  -- Format: list of objects: { section_id: "sec_a", questions: ["uuid1", "uuid2"] }
  sections jsonb not null,
  
  status text check (status in ('draft','finalized','archived')) default 'draft',
  
  created_at timestamptz default now()
);

create index idx_generated_exams_org on generated_exams(organization_id);
create index idx_generated_exams_blueprint on generated_exams(blueprint_id);

alter table generated_exams enable row level security;

create policy "Org access generated_exams" on generated_exams for all
  using (organization_id = get_my_org());
