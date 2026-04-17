-- 00000000000004_question_metadata.sql

-- Add a JSONB metadata block to questions to house confidence_score and other future opaque attributes
alter table questions add column metadata jsonb default '{}'::jsonb;
