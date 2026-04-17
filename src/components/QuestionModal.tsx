'use client'

import { useState, useEffect } from 'react'
import type { Question, SubjectNode, QuestionFormData, QuestionType, DifficultyLevel } from '@/lib/types'

const BT_LABELS: Record<number, string> = {
  1: 'Remember', 2: 'Understand', 3: 'Apply',
  4: 'Analyze', 5: 'Evaluate', 6: 'Create',
}

interface Props {
  open: boolean
  initial?: Question | null
  subjects: SubjectNode[]
  defaultSubjectId?: string
  defaultTopicId?: string
  defaultSubtopicId?: string
  onSave: (data: QuestionFormData) => Promise<void>
  onClose: () => void
}

const EMPTY: QuestionFormData = {
  subject_id: '',
  topic_id: '',
  subtopic_id: '',
  question_text: '',
  question_type: 'mcq',
  marks: 2,
  difficulty: 'medium',
  bt_level: 1,
  tags: [],
}

export default function QuestionModal({
  open, initial, subjects, defaultSubjectId, defaultTopicId, defaultSubtopicId, onSave, onClose,
}: Props) {
  const [form, setForm] = useState<QuestionFormData>(EMPTY)
  const [tagInput, setTagInput] = useState('')
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    if (!open) return
    if (initial) {
      setForm({
        subject_id: initial.subject_id,
        topic_id: initial.topic_id,
        subtopic_id: initial.subtopic_id ?? '',
        question_text: initial.question_text,
        question_type: initial.question_type,
        marks: initial.marks,
        difficulty: initial.difficulty,
        bt_level: initial.bt_level,
        tags: initial.tags.map(t => t.name),
      })
    } else {
      setForm({
        ...EMPTY,
        subject_id: defaultSubjectId ?? '',
        topic_id: defaultTopicId ?? '',
        subtopic_id: defaultSubtopicId ?? '',
      })
    }
    setTagInput('')
    setError('')
  }, [open, initial, defaultSubjectId, defaultTopicId, defaultSubtopicId])

  if (!open) return null

  const set = (key: keyof QuestionFormData, value: unknown) =>
    setForm(f => ({ ...f, [key]: value }))

  const selectedSubject = subjects.find(s => s.id === form.subject_id)
  const topics = selectedSubject?.topics ?? []
  const selectedTopic = topics.find(t => t.id === form.topic_id)
  const subtopics = selectedTopic?.subtopics ?? []

  const addTag = () => {
    const t = tagInput.trim().toLowerCase()
    if (t && !form.tags.includes(t)) set('tags', [...form.tags, t])
    setTagInput('')
  }
  const removeTag = (t: string) => set('tags', form.tags.filter(x => x !== t))

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!form.subject_id || !form.topic_id || !form.question_text.trim()) {
      setError('Subject, topic, and question text are required.')
      return
    }
    setSaving(true)
    setError('')
    try {
      await onSave({ ...form, subtopic_id: form.subtopic_id || undefined })
      onClose()
    } catch (err: unknown) {
      setError((err as Error).message ?? 'Failed to save question.')
    } finally {
      setSaving(false)
    }
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center p-4"
      style={{ background: 'rgba(0,0,0,0.7)', backdropFilter: 'blur(4px)' }}
      onClick={e => e.target === e.currentTarget && onClose()}
    >
      <div
        className="w-full max-w-2xl rounded-2xl overflow-hidden fade-in"
        style={{
          background: 'var(--bg-surface)',
          border: '1px solid var(--border)',
          boxShadow: 'var(--shadow-lg)',
          maxHeight: '90vh',
          overflowY: 'auto',
        }}
      >
        {/* Header */}
        <div
          className="flex items-center justify-between px-6 py-4"
          style={{ borderBottom: '1px solid var(--border)', background: 'var(--bg-elevated)' }}
        >
          <h2 className="text-base font-semibold" style={{ color: 'var(--text-primary)' }}>
            {initial ? 'Edit Question' : 'New Question'}
          </h2>
          <button
            onClick={onClose}
            className="text-lg leading-none"
            style={{ color: 'var(--text-muted)', background: 'none', border: 'none', cursor: 'pointer' }}
          >
            ✕
          </button>
        </div>

        {/* Form */}
        <form onSubmit={handleSubmit} className="flex flex-col gap-5 p-6">
          {/* Subject / Topic / Subtopic */}
          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className="label">Subject *</label>
              <select className="select" value={form.subject_id}
                onChange={e => { set('subject_id', e.target.value); set('topic_id', ''); set('subtopic_id', '') }}>
                <option value="">Select…</option>
                {subjects.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}
              </select>
            </div>
            <div>
              <label className="label">Topic *</label>
              <select className="select" value={form.topic_id}
                onChange={e => { set('topic_id', e.target.value); set('subtopic_id', '') }}
                disabled={!form.subject_id}>
                <option value="">Select…</option>
                {topics.map(t => <option key={t.id} value={t.id}>{t.name}</option>)}
              </select>
            </div>
            <div>
              <label className="label">Subtopic</label>
              <select className="select" value={form.subtopic_id}
                onChange={e => set('subtopic_id', e.target.value)}
                disabled={!form.topic_id}>
                <option value="">None</option>
                {subtopics.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}
              </select>
            </div>
          </div>

          {/* Question text */}
          <div>
            <label className="label">Question Text *</label>
            <textarea
              className="input"
              rows={4}
              placeholder="Enter the question…"
              value={form.question_text}
              onChange={e => set('question_text', e.target.value)}
              style={{ resize: 'vertical' }}
            />
          </div>

          {/* Type / Difficulty / Marks */}
          <div className="grid grid-cols-3 gap-3">
            <div>
              <label className="label">Question Type *</label>
              <select className="select" value={form.question_type}
                onChange={e => set('question_type', e.target.value as QuestionType)}>
                <option value="mcq">MCQ</option>
                <option value="subjective">Subjective</option>
                <option value="numerical">Numerical</option>
              </select>
            </div>
            <div>
              <label className="label">Difficulty *</label>
              <select className="select" value={form.difficulty}
                onChange={e => set('difficulty', e.target.value as DifficultyLevel)}>
                <option value="easy">Easy</option>
                <option value="medium">Medium</option>
                <option value="hard">Hard</option>
              </select>
            </div>
            <div>
              <label className="label">Marks *</label>
              <input className="input" type="number" min={1} max={100}
                value={form.marks} onChange={e => set('marks', Number(e.target.value))} />
            </div>
          </div>

          {/* Bloom's Taxonomy level */}
          <div>
            <label className="label">Bloom's Taxonomy Level *</label>
            <div className="flex gap-2 flex-wrap">
              {[1, 2, 3, 4, 5, 6].map(n => (
                <button
                  key={n}
                  type="button"
                  onClick={() => set('bt_level', n)}
                  className="rounded-lg px-3 py-1.5 text-xs font-medium transition-all"
                  style={{
                    background: form.bt_level === n ? 'var(--accent)' : 'var(--bg-elevated)',
                    color: form.bt_level === n ? '#fff' : 'var(--text-secondary)',
                    border: `1px solid ${form.bt_level === n ? 'var(--accent)' : 'var(--border)'}`,
                    boxShadow: form.bt_level === n ? '0 0 10px var(--accent-glow)' : 'none',
                  }}
                >
                  BT{n} {BT_LABELS[n]}
                </button>
              ))}
            </div>
          </div>

          {/* Tags */}
          <div>
            <label className="label">Tags</label>
            <div className="flex gap-2">
              <input
                className="input"
                placeholder="Add tag…"
                value={tagInput}
                onChange={e => setTagInput(e.target.value)}
                onKeyDown={e => { if (e.key === 'Enter') { e.preventDefault(); addTag() } }}
              />
              <button type="button" className="btn-ghost" onClick={addTag}>Add</button>
            </div>
            {form.tags.length > 0 && (
              <div className="flex flex-wrap gap-2 mt-2">
                {form.tags.map(t => (
                  <span key={t} className="badge badge-accent flex items-center gap-1">
                    #{t}
                    <button
                      type="button"
                      onClick={() => removeTag(t)}
                      style={{ background: 'none', border: 'none', cursor: 'pointer', color: 'inherit', lineHeight: 1, padding: 0 }}
                    >×</button>
                  </span>
                ))}
              </div>
            )}
          </div>

          {/* Error */}
          {error && (
            <p className="text-sm px-3 py-2 rounded-lg" style={{ background: 'rgba(248,113,113,.1)', color: 'var(--danger)' }}>
              {error}
            </p>
          )}

          {/* Actions */}
          <div className="flex justify-end gap-3 pt-2" style={{ borderTop: '1px solid var(--border)' }}>
            <button type="button" className="btn-ghost" onClick={onClose}>Cancel</button>
            <button type="submit" className="btn-accent" disabled={saving}>
              {saving ? 'Saving…' : initial ? 'Save Changes' : 'Create Question'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
