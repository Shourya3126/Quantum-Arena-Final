// Typed API client — all calls go through this module

const BASE = process.env.NEXT_PUBLIC_API_URL ?? 'http://localhost:8000'

async function req<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...options?.headers },
    ...options,
  })
  if (!res.ok) {
    const text = await res.text().catch(() => res.statusText)
    throw new Error(`API ${res.status}: ${text}`)
  }
  if (res.status === 204) return undefined as T
  return res.json()
}

// ── Subjects ──────────────────────────────────────────────────────────────

import type { 
  Subject, SubjectNode, Topic, Subtopic, Question, QuestionFormData,
  BlueprintOut, BlueprintFullOut,
  ExamOut, ExamFullOut
} from './types'

export const subjectsApi = {
  list: (orgId: string) =>
    req<Subject[]>(`/api/subjects?organization_id=${orgId}`),

  get: (id: string) =>
    req<Subject>(`/api/subjects/${id}`),

  tree: (subjectId: string) =>
    req<SubjectNode>(`/api/subjects/${subjectId}/tree`),

  create: (data: { name: string; organization_id: string }) =>
    req<Subject>('/api/subjects', { method: 'POST', body: JSON.stringify(data) }),

  update: (id: string, data: { name?: string }) =>
    req<Subject>(`/api/subjects/${id}`, { method: 'PATCH', body: JSON.stringify(data) }),

  delete: (id: string) =>
    req<void>(`/api/subjects/${id}`, { method: 'DELETE' }),
}

// ── Topics ────────────────────────────────────────────────────────────────

export const topicsApi = {
  list: (subjectId: string) =>
    req<Topic[]>(`/api/topics?subject_id=${subjectId}`),

  create: (data: { name: string; subject_id: string; weightage?: number }) =>
    req<Topic>('/api/topics', { method: 'POST', body: JSON.stringify(data) }),

  update: (id: string, data: { name?: string; weightage?: number }) =>
    req<Topic>(`/api/topics/${id}`, { method: 'PATCH', body: JSON.stringify(data) }),

  delete: (id: string) =>
    req<void>(`/api/topics/${id}`, { method: 'DELETE' }),
}

// ── Subtopics ─────────────────────────────────────────────────────────────

export const subtopicsApi = {
  list: (topicId: string) =>
    req<Subtopic[]>(`/api/subtopics?topic_id=${topicId}`),

  create: (data: { name: string; topic_id: string }) =>
    req<Subtopic>('/api/subtopics', { method: 'POST', body: JSON.stringify(data) }),

  update: (id: string, data: { name?: string }) =>
    req<Subtopic>(`/api/subtopics/${id}`, { method: 'PATCH', body: JSON.stringify(data) }),

  delete: (id: string) =>
    req<void>(`/api/subtopics/${id}`, { method: 'DELETE' }),
}

// ── Questions ─────────────────────────────────────────────────────────────

export interface QuestionFilters {
  organization_id: string
  topic_id?: string
  subtopic_id?: string
  difficulty?: string
  bt_level?: number
  question_type?: string
  tag?: string
  limit?: number
  offset?: number
}

export const questionsApi = {
  list: (filters: QuestionFilters) => {
    const params = new URLSearchParams()
    Object.entries(filters).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') params.set(k, String(v))
    })
    return req<Question[]>(`/api/questions?${params}`)
  },

  get: (id: string) =>
    req<Question>(`/api/questions/${id}`),

  create: (orgId: string, userId: string, data: QuestionFormData) =>
    req<Question>('/api/questions', {
      method: 'POST',
      body: JSON.stringify({ ...data, organization_id: orgId, created_by: userId }),
    }),

  update: (id: string, data: Partial<QuestionFormData>) =>
    req<Question>(`/api/questions/${id}`, { method: 'PATCH', body: JSON.stringify(data) }),

  delete: (id: string) =>
    req<void>(`/api/questions/${id}`, { method: 'DELETE' }),
}

// ── Blueprints ────────────────────────────────────────────────────────────

export const blueprintsApi = {
  generate: (orgId: string, userId: string, data: { subject_id: string; source_document_id?: string; name?: string }) =>
    req<BlueprintOut>(`/api/blueprints/generate?organization_id=${orgId}&user_id=${userId}`, {
      method: 'POST',
      body: JSON.stringify(data),
    }),

  get: (id: string) =>
    req<BlueprintFullOut>(`/api/blueprints/${id}`),

  update: (id: string, data: Partial<BlueprintFullOut>) =>
    req<BlueprintOut>(`/api/blueprints/${id}/editor`, {
      method: 'PUT',
      body: JSON.stringify(data),
    }),
}

// ── Exams ─────────────────────────────────────────────────────────────────

export const examsApi = {
  generate: (blueprint_id: string) =>
    req<ExamOut>(`/api/exams/generate`, {
      method: 'POST',
      body: JSON.stringify({ blueprint_id }),
    }),

  get: (id: string) =>
    req<ExamFullOut>(`/api/exams/${id}`),

  replaceQuestion: (id: string, section_id: string, question_id: string) =>
    req<{ status: string, new_ref: any }>(`/api/exams/${id}/replace`, {
      method: 'PUT',
      body: JSON.stringify({ section_id, question_id })
    }),

  regenerateQuestion: (id: string, section_id: string, question_id: string) =>
    req<{ status: string, new_ref: any }>(`/api/exams/${id}/regenerate`, {
      method: 'PUT',
      body: JSON.stringify({ section_id, question_id })
    }),

  deleteQuestion: (id: string, section_id: string, question_id: string) =>
    req<{ status: string }>(`/api/exams/${id}/sections/${section_id}/questions/${question_id}`, {
      method: 'DELETE'
    }),

  submitFeedback: (id: string, question_id: string, rating: number, issue_flag?: string) =>
    req<{ status: string }>(`/api/exams/${id}/questions/${question_id}/feedback`, {
      method: 'POST',
      body: JSON.stringify({ user_id: 'test-user-id', rating, issue_flag: issue_flag || null })
    }),
}


