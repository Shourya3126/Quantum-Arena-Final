'use client'

import { useState } from 'react'
import type { SubjectNode, TopicNode, SubtopicNode } from '@/lib/types'

interface Props {
  subjects: SubjectNode[]
  selectedSubtopicId?: string
  selectedTopicId?: string
  onSelectTopic: (topicId: string, subjectId: string) => void
  onSelectSubtopic: (subtopicId: string, topicId: string, subjectId: string) => void
  onAddSubject: () => void
  onAddTopic: (subjectId: string) => void
  onAddSubtopic: (topicId: string, subjectId: string) => void
  onDeleteSubject: (subjectId: string) => void
  onDeleteTopic: (topicId: string) => void
  onDeleteSubtopic: (subtopicId: string) => void
}

export default function TaxonomyTree({
  subjects,
  selectedSubtopicId,
  selectedTopicId,
  onSelectTopic,
  onSelectSubtopic,
  onAddSubject,
  onAddTopic,
  onAddSubtopic,
  onDeleteSubject,
  onDeleteTopic,
  onDeleteSubtopic,
}: Props) {
  const [expandedSubjects, setExpandedSubjects] = useState<Set<string>>(new Set())
  const [expandedTopics, setExpandedTopics] = useState<Set<string>>(new Set())

  const toggleSubject = (id: string) =>
    setExpandedSubjects(prev => {
      const next = new Set(prev)
      next.has(id) ? next.delete(id) : next.add(id)
      return next
    })

  const toggleTopic = (id: string) =>
    setExpandedTopics(prev => {
      const next = new Set(prev)
      next.has(id) ? next.delete(id) : next.add(id)
      return next
    })

  return (
    <div className="flex flex-col h-full">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 border-b" style={{ borderColor: 'var(--border)' }}>
        <span className="text-xs font-semibold tracking-widest uppercase" style={{ color: 'var(--text-muted)' }}>
          Taxonomy
        </span>
        <button
          onClick={onAddSubject}
          className="btn-accent"
          style={{ padding: '0.3rem 0.7rem', fontSize: '0.78rem' }}
          title="Add subject"
        >
          + Subject
        </button>
      </div>

      {/* Tree */}
      <div className="flex-1 overflow-y-auto py-2">
        {subjects.length === 0 && (
          <p className="px-4 py-6 text-center text-sm" style={{ color: 'var(--text-muted)' }}>
            No subjects yet. Add one above.
          </p>
        )}

        {subjects.map(subject => (
          <div key={subject.id} className="fade-in">
            {/* Subject row */}
            <div
              className="group flex items-center gap-1 px-3 py-1.5 cursor-pointer rounded mx-2 transition-colors"
              style={{ background: expandedSubjects.has(subject.id) ? 'var(--bg-elevated)' : 'transparent' }}
              onClick={() => toggleSubject(subject.id)}
            >
              <ChevronIcon open={expandedSubjects.has(subject.id)} />
              <BookIcon />
              <span className="flex-1 text-sm font-medium truncate" style={{ color: 'var(--text-primary)' }}>
                {subject.name}
              </span>
              <div className="opacity-0 group-hover:opacity-100 flex gap-1 transition-opacity">
                <IconBtn title="Add topic" onClick={e => { e.stopPropagation(); onAddTopic(subject.id) }}>＋</IconBtn>
                <IconBtn title="Delete subject" danger onClick={e => { e.stopPropagation(); onDeleteSubject(subject.id) }}>✕</IconBtn>
              </div>
            </div>

            {/* Topics */}
            {expandedSubjects.has(subject.id) && (
              <div className="ml-4">
                {subject.topics.map(topic => (
                  <div key={topic.id}>
                    {/* Topic row */}
                    <div
                      className="group flex items-center gap-1 px-3 py-1.5 cursor-pointer rounded mx-2 transition-colors"
                      style={{
                        background: selectedTopicId === topic.id && !selectedSubtopicId
                          ? 'var(--accent-dim)'
                          : expandedTopics.has(topic.id) ? 'var(--bg-elevated)' : 'transparent',
                      }}
                      onClick={() => {
                        toggleTopic(topic.id)
                        onSelectTopic(topic.id, subject.id)
                      }}
                    >
                      <ChevronIcon open={expandedTopics.has(topic.id)} />
                      <FolderIcon />
                      <span
                        className="flex-1 text-sm truncate"
                        style={{ color: selectedTopicId === topic.id ? 'var(--accent)' : 'var(--text-primary)' }}
                      >
                        {topic.name}
                      </span>
                      <WeightBadge w={topic.weightage} />
                      <div className="opacity-0 group-hover:opacity-100 flex gap-1 transition-opacity">
                        <IconBtn title="Add subtopic" onClick={e => { e.stopPropagation(); onAddSubtopic(topic.id, subject.id) }}>＋</IconBtn>
                        <IconBtn title="Delete topic" danger onClick={e => { e.stopPropagation(); onDeleteTopic(topic.id) }}>✕</IconBtn>
                      </div>
                    </div>

                    {/* Subtopics */}
                    {expandedTopics.has(topic.id) && (
                      <div className="ml-4">
                        {topic.subtopics.map(sub => (
                          <div
                            key={sub.id}
                            className="group flex items-center gap-1 px-3 py-1.5 cursor-pointer rounded mx-2 transition-colors"
                            style={{
                              background: selectedSubtopicId === sub.id ? 'var(--accent-dim)' : 'transparent',
                            }}
                            onClick={() => onSelectSubtopic(sub.id, topic.id, subject.id)}
                          >
                            <span style={{ color: 'var(--text-muted)', fontSize: '0.6rem' }}>◉</span>
                            <span
                              className="flex-1 text-xs truncate"
                              style={{ color: selectedSubtopicId === sub.id ? 'var(--accent)' : 'var(--text-secondary)' }}
                            >
                              {sub.name}
                            </span>
                            <div className="opacity-0 group-hover:opacity-100 transition-opacity">
                              <IconBtn title="Delete subtopic" danger onClick={e => { e.stopPropagation(); onDeleteSubtopic(sub.id) }}>✕</IconBtn>
                            </div>
                          </div>
                        ))}
                        {topic.subtopics.length === 0 && (
                          <p className="px-3 py-1 text-xs" style={{ color: 'var(--text-muted)' }}>No subtopics</p>
                        )}
                      </div>
                    )}
                  </div>
                ))}
                {subject.topics.length === 0 && (
                  <p className="px-3 py-1 text-xs" style={{ color: 'var(--text-muted)' }}>No topics</p>
                )}
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  )
}

// ── Small helpers ──────────────────────────────────────────────────────────

function ChevronIcon({ open }: { open: boolean }) {
  return (
    <span
      className="text-xs transition-transform duration-150"
      style={{
        color: 'var(--text-muted)',
        display: 'inline-block',
        transform: open ? 'rotate(90deg)' : 'rotate(0deg)',
        minWidth: '10px',
      }}
    >
      ›
    </span>
  )
}

function BookIcon() {
  return <span style={{ fontSize: '0.8rem' }}>📚</span>
}

function FolderIcon() {
  return <span style={{ fontSize: '0.75rem' }}>📁</span>
}

function WeightBadge({ w }: { w: number }) {
  if (w <= 1) return null
  return (
    <span className="badge badge-accent" style={{ fontSize: '0.65rem', padding: '1px 5px' }}>
      ×{w}
    </span>
  )
}

function IconBtn({
  children, title, danger, onClick,
}: {
  children: React.ReactNode
  title: string
  danger?: boolean
  onClick: (e: React.MouseEvent) => void
}) {
  return (
    <button
      title={title}
      onClick={onClick}
      className="transition-colors"
      style={{
        background: 'transparent',
        border: 'none',
        cursor: 'pointer',
        color: danger ? 'var(--danger)' : 'var(--accent)',
        fontSize: '0.7rem',
        padding: '2px 4px',
        borderRadius: '4px',
        lineHeight: 1,
      }}
    >
      {children}
    </button>
  )
}
