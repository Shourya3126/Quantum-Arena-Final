// Shared TypeScript types matching backend schemas

export type QuestionType = 'mcq' | 'subjective' | 'numerical'
export type DifficultyLevel = 'easy' | 'medium' | 'hard'

export interface Tag {
  id: string
  name: string
}

export interface Subject {
  id: string
  name: string
  organization_id: string
}

export interface Topic {
  id: string
  name: string
  subject_id: string
  weightage: number
}

export interface Subtopic {
  id: string
  name: string
  topic_id: string
}

export interface Question {
  id: string
  subject_id: string
  topic_id: string
  subtopic_id: string | null
  organization_id: string
  created_by: string | null
  question_text: string
  question_type: QuestionType
  marks: number
  difficulty: DifficultyLevel
  bt_level: number
  times_asked: number
  is_generated: boolean
  tags: Tag[]
}

// Taxonomy tree types
export interface SubtopicNode {
  id: string
  name: string
}

export interface TopicNode {
  id: string
  name: string
  weightage: number
  subtopics: SubtopicNode[]
}

export interface SubjectNode {
  id: string
  name: string
  topics: TopicNode[]
}

// Form types
export interface QuestionFormData {
  subject_id: string
  topic_id: string
  subtopic_id?: string
  question_text: string
  question_type: QuestionType
  marks: number
  difficulty: DifficultyLevel
  bt_level: number
  tags: string[]
}

// ── Blueprints ────────────────────────────────────────────────────────────

export interface SectionConfig {
  id: string
  name: string
  description: string | null
  question_type: QuestionType | 'mixed'
  count: number
  marks_each: number | null
  attempt_count: number | null
}

export interface DifficultyDistribution {
  easy: number
  medium: number
  hard: number
}

export interface SubtopicPriorityRule {
  id?: string
  subtopic_id: string
  topic_id: string
  priority_weight: number
  sort_order: number
  min_questions: number
  max_questions: number | null
}

export interface ConstraintRule {
  id?: string
  constraint_type: 'must_include' | 'must_exclude' | 'prefer' | 'avoid'
  target_type: 'topic' | 'subtopic' | 'tag' | 'question'
  target_id: string
  reason: string | null
}

export interface BlueprintOut {
  id: string
  organization_id: string
  subject_id: string
  name: string
  blueprint_data: { sections: SectionConfig[] }
  total_marks: number
  total_questions: number
  difficulty_distribution: DifficultyDistribution
  status: string
  version: number
}

export interface BlueprintFullOut extends BlueprintOut {
  priorities: SubtopicPriorityRule[]
  constraints: ConstraintRule[]
}

// ── Exams ─────────────────────────────────────────────────────────────────

export interface ExamSectionData {
  section_id: string
  questions: string[] // UUIDs
}

export interface ExamOut {
  id: string
  organization_id: string
  blueprint_id: string
  status: string
  sections: ExamSectionData[]
  created_at: string
}

export interface ExamSectionHydrated {
  section_id: string
  questions: Question[] // Hydrated full question objects
}

export interface ExamFullOut extends Omit<ExamOut, 'sections'> {
  hydrated_sections: ExamSectionHydrated[]
}


