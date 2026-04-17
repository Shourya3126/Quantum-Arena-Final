'use client'

import { useState } from 'react'
import type { Question, DifficultyLevel, QuestionType } from '@/lib/types'

const BT_LABELS: Record<number, string> = {
  1: 'Remember', 2: 'Understand', 3: 'Apply',
  4: 'Analyze', 5: 'Evaluate', 6: 'Create',
}

interface Props {
  questions: Question[]
  loading: boolean
  onAdd: () => void
  onEdit: (q: Question) => void
  onDelete: (id: string) => void
  // Filter state — controlled by parent
  filters: {
    difficulty: string
    question_type: string
    bt_level: string
    tag: string
  }
  onFilterChange: (key: string, value: string) => void
}

export default function QuestionBank({
  questions, loading, onAdd, onEdit, onDelete, filters, onFilterChange,
}: Props) {
  const [confirmDelete, setConfirmDelete] = useState<string | null>(null)

  const handleDelete = (id: string) => {
    if (confirmDelete === id) {
      onDelete(id)
      setConfirmDelete(null)
    } else {
      setConfirmDelete(id)
      setTimeout(() => setConfirmDelete(null), 3000)
    }
  }

  return (
    <div className="flex flex-col h-full gap-4">
      {/* Toolbar */}
      <div
        className="flex flex-wrap items-center gap-3 p-3 rounded-lg"
        style={{ background: 'var(--bg-surface)', border: '1px solid var(--border)' }}
      >
        <FiltersRow filters={filters} onChange={onFilterChange} />
        <div className="ml-auto">
          <button className="btn-accent" onClick={onAdd}>+ Add Question</button>
        </div>
      </div>

      {/* Count */}
      <p className="text-xs" style={{ color: 'var(--text-muted)' }}>
        {loading ? 'Loading…' : `${questions.length} question${questions.length !== 1 ? 's' : ''}`}
      </p>

      {/* List */}
      <div className="flex-1 overflow-y-auto flex flex-col gap-3">
        {loading && <SkeletonList />}

        {!loading && questions.length === 0 && (
          <EmptyState onAdd={onAdd} />
        )}

        {!loading && questions.map(q => (
          <QuestionCard
            key={q.id}
            question={q}
            confirmingDelete={confirmDelete === q.id}
            onEdit={() => onEdit(q)}
            onDelete={() => handleDelete(q.id)}
          />
        ))}
      </div>
    </div>
  )
}

// ── Question Card ──────────────────────────────────────────────────────────

function QuestionCard({ question: q, confirmingDelete, onEdit, onDelete }: {
  question: Question
  confirmingDelete: boolean
  onEdit: () => void
  onDelete: () => void
}) {
  const [expanded, setExpanded] = useState(false)

  return (
    <div
      className="fade-in rounded-xl p-4 transition-all"
      style={{
        background: 'var(--bg-surface)',
        border: `1px solid ${confirmingDelete ? 'var(--danger)' : 'var(--border)'}`,
        boxShadow: 'var(--shadow-sm)',
      }}
    >
      {/* Top row */}
      <div className="flex items-start gap-3">
        {/* Badges */}
        <div className="flex flex-col gap-1.5 pt-0.5 shrink-0">
          <DiffBadge d={q.difficulty} />
          <TypeBadge t={q.question_type} />
        </div>

        {/* Text */}
        <div
          className="flex-1 text-sm cursor-pointer leading-relaxed"
          style={{ color: 'var(--text-primary)' }}
          onClick={() => setExpanded(e => !e)}
        >
          <span className={expanded ? '' : 'line-clamp-2'}>{q.question_text}</span>
        </div>

        {/* Actions */}
        <div className="flex items-center gap-2 shrink-0">
          <button className="btn-ghost" style={{ padding: '0.3rem 0.7rem', fontSize: '0.78rem' }} onClick={onEdit}>
            Edit
          </button>
          <button
            className="btn-danger"
            style={{ padding: '0.3rem 0.7rem', fontSize: '0.78rem' }}
            onClick={onDelete}
            title={confirmingDelete ? 'Click again to confirm delete' : 'Delete question'}
          >
            {confirmingDelete ? 'Confirm?' : 'Delete'}
          </button>
        </div>
      </div>

      {/* Meta row */}
      <div className="flex flex-wrap items-center gap-2 mt-3">
        <MetaPill label="Marks" value={String(q.marks)} />
        <MetaPill label={`BT${q.bt_level}`} value={BT_LABELS[q.bt_level] ?? 'Unknown'} />
        <MetaPill label="Asked" value={String(q.times_asked)} />
        {q.is_generated && (
          <span className="badge badge-info">AI-generated</span>
        )}
        {q.tags.map(tag => (
          <span key={tag.id} className="badge badge-accent">#{tag.name}</span>
        ))}
      </div>
    </div>
  )
}

// ── Filters ────────────────────────────────────────────────────────────────

function FiltersRow({ filters, onChange }: {
  filters: Props['filters']
  onChange: Props['onFilterChange']
}) {
  return (
    <>
      <div style={{ minWidth: 130 }}>
        <select
          className="select"
          value={filters.difficulty}
          onChange={e => onChange('difficulty', e.target.value)}
        >
          <option value="">All difficulties</option>
          <option value="easy">Easy</option>
          <option value="medium">Medium</option>
          <option value="hard">Hard</option>
        </select>
      </div>

      <div style={{ minWidth: 140 }}>
        <select
          className="select"
          value={filters.question_type}
          onChange={e => onChange('question_type', e.target.value)}
        >
          <option value="">All types</option>
          <option value="mcq">MCQ</option>
          <option value="subjective">Subjective</option>
          <option value="numerical">Numerical</option>
        </select>
      </div>

      <div style={{ minWidth: 110 }}>
        <select
          className="select"
          value={filters.bt_level}
          onChange={e => onChange('bt_level', e.target.value)}
        >
          <option value="">All BT levels</option>
          {[1, 2, 3, 4, 5, 6].map(n => (
            <option key={n} value={String(n)}>
              BT{n} – {BT_LABELS[n]}
            </option>
          ))}
        </select>
      </div>

      <div style={{ minWidth: 120 }}>
        <input
          className="input"
          placeholder="Filter by tag…"
          value={filters.tag}
          onChange={e => onChange('tag', e.target.value)}
        />
      </div>
    </>
  )
}

// ── Mini helpers ───────────────────────────────────────────────────────────

function DiffBadge({ d }: { d: DifficultyLevel }) {
  const cls = d === 'easy' ? 'badge-easy' : d === 'medium' ? 'badge-medium' : 'badge-hard'
  return <span className={`badge ${cls}`}>{d}</span>
}

function TypeBadge({ t }: { t: QuestionType }) {
  const labels: Record<QuestionType, string> = { mcq: 'MCQ', subjective: 'Subj', numerical: 'Num' }
  return <span className="badge badge-info">{labels[t]}</span>
}

function MetaPill({ label, value }: { label: string; value: string }) {
  return (
    <span className="flex items-center gap-1 text-xs rounded-md px-2 py-0.5"
      style={{ background: 'var(--bg-elevated)', color: 'var(--text-secondary)' }}>
      <span style={{ color: 'var(--text-muted)' }}>{label}:</span>
      <span style={{ color: 'var(--text-primary)' }}>{value}</span>
    </span>
  )
}

function EmptyState({ onAdd }: { onAdd: () => void }) {
  return (
    <div className="flex flex-col items-center gap-4 py-16 text-center">
      <span style={{ fontSize: '3rem' }}>📝</span>
      <div>
        <p className="font-medium" style={{ color: 'var(--text-primary)' }}>No questions yet</p>
        <p className="text-sm mt-1" style={{ color: 'var(--text-muted)' }}>
          Select a topic or subtopic from the tree, then add questions.
        </p>
      </div>
      <button className="btn-accent" onClick={onAdd}>+ Add First Question</button>
    </div>
  )
}

function SkeletonList() {
  return (
    <>
      {[1, 2, 3].map(i => (
        <div key={i} className="rounded-xl p-4 h-24 shimmer" />
      ))}
    </>
  )
}
