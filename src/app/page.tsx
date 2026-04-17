'use client'

import { useState, useEffect, useCallback } from 'react'
import TaxonomyTree from '@/components/TaxonomyTree'
import QuestionBank from '@/components/QuestionBank'
import QuestionModal from '@/components/QuestionModal'
import NameModal from '@/components/NameModal'
import { subjectsApi, topicsApi, subtopicsApi, questionsApi } from '@/lib/api'
import type { SubjectNode, Question, QuestionFormData } from '@/lib/types'

// ─── Demo org/user IDs — replace with real auth when Supabase Auth is wired ───
const ORG_ID = process.env.NEXT_PUBLIC_DEMO_ORG_ID ?? 'demo-org-id'
const USER_ID = process.env.NEXT_PUBLIC_DEMO_USER_ID ?? 'demo-user-id'

export default function QuestionBankPage() {
  // Taxonomy
  const [subjects, setSubjects] = useState<SubjectNode[]>([])
  const [treeLoading, setTreeLoading] = useState(true)

  // Selection state
  const [selectedSubjectId, setSelectedSubjectId] = useState<string>('')
  const [selectedTopicId, setSelectedTopicId] = useState<string>('')
  const [selectedSubtopicId, setSelectedSubtopicId] = useState<string>('')

  // Questions
  const [questions, setQuestions] = useState<Question[]>([])
  const [questionsLoading, setQuestionsLoading] = useState(false)

  // Filters
  const [filters, setFilters] = useState({ difficulty: '', question_type: '', bt_level: '', tag: '' })

  // Modals
  const [qModal, setQModal] = useState<{ open: boolean; editing: Question | null }>({ open: false, editing: null })
  const [subjectModal, setSubjectModal] = useState(false)
  const [topicModal, setTopicModal] = useState<string | null>(null)       // holds parent subject_id
  const [subtopicModal, setSubtopicModal] = useState<string | null>(null) // holds parent topic_id

  // ── Load taxonomy tree ─────────────────────────────────────────────────────

  const loadTree = useCallback(async () => {
    setTreeLoading(true)
    try {
      const subjectList = await subjectsApi.list(ORG_ID)
      const trees = await Promise.all(subjectList.map(s => subjectsApi.tree(s.id)))
      setSubjects(trees)
    } catch (e) {
      console.error('Failed to load taxonomy', e)
    } finally {
      setTreeLoading(false)
    }
  }, [])

  useEffect(() => { loadTree() }, [loadTree])

  // ── Load questions ─────────────────────────────────────────────────────────

  const loadQuestions = useCallback(async () => {
    if (!selectedTopicId && !selectedSubtopicId) {
      setQuestions([])
      return
    }
    setQuestionsLoading(true)
    try {
      const qs = await questionsApi.list({
        organization_id: ORG_ID,
        topic_id: selectedTopicId || undefined,
        subtopic_id: selectedSubtopicId || undefined,
        difficulty: filters.difficulty || undefined,
        bt_level: filters.bt_level ? Number(filters.bt_level) : undefined,
        question_type: filters.question_type || undefined,
        tag: filters.tag || undefined,
      })
      setQuestions(qs)
    } catch (e) {
      console.error('Failed to load questions', e)
    } finally {
      setQuestionsLoading(false)
    }
  }, [selectedTopicId, selectedSubtopicId, filters])

  useEffect(() => { loadQuestions() }, [loadQuestions])

  // ── Taxonomy actions ──────────────────────────────────────────────────────

  const handleAddSubject = async (name: string) => {
    await subjectsApi.create({ name, organization_id: ORG_ID })
    await loadTree()
  }

  const handleAddTopic = async (name: string, subjectId: string) => {
    await topicsApi.create({ name, subject_id: subjectId })
    await loadTree()
  }

  const handleAddSubtopic = async (name: string, topicId: string) => {
    await subtopicsApi.create({ name, topic_id: topicId })
    await loadTree()
  }

  const handleDeleteSubject = async (id: string) => {
    await subjectsApi.delete(id)
    if (selectedSubjectId === id) { setSelectedSubjectId(''); setSelectedTopicId(''); setSelectedSubtopicId('') }
    await loadTree()
  }

  const handleDeleteTopic = async (id: string) => {
    await topicsApi.delete(id)
    if (selectedTopicId === id) { setSelectedTopicId(''); setSelectedSubtopicId('') }
    await loadTree()
  }

  const handleDeleteSubtopic = async (id: string) => {
    await subtopicsApi.delete(id)
    if (selectedSubtopicId === id) setSelectedSubtopicId('')
    await loadTree()
  }

  // ── Question actions ──────────────────────────────────────────────────────

  const handleSaveQuestion = async (data: QuestionFormData) => {
    if (qModal.editing) {
      await questionsApi.update(qModal.editing.id, data)
    } else {
      await questionsApi.create(ORG_ID, USER_ID, data)
    }
    await loadQuestions()
  }

  const handleDeleteQuestion = async (id: string) => {
    await questionsApi.delete(id)
    setQuestions(qs => qs.filter(q => q.id !== id))
  }

  // ── Derived UI state ──────────────────────────────────────────────────────

  const contextLabel = selectedSubtopicId
    ? 'Showing questions for selected subtopic'
    : selectedTopicId
    ? 'Showing questions for selected topic'
    : 'Select a topic or subtopic to view questions'

  return (
    <div className="flex h-screen overflow-hidden" style={{ background: 'var(--bg-base)' }}>
      {/* ── Left sidebar: Taxonomy Tree ─────────────────────────────────────── */}
      <aside
        className="flex flex-col shrink-0"
        style={{
          width: 280,
          background: 'var(--bg-surface)',
          borderRight: '1px solid var(--border)',
        }}
      >
        {/* App Brand */}
        <div
          className="flex items-center gap-2 px-4 py-3"
          style={{ borderBottom: '1px solid var(--border)' }}
        >
          <span style={{ fontSize: '1.3rem' }}>🎓</span>
          <div>
            <p className="text-sm font-bold" style={{ color: 'var(--text-primary)', letterSpacing: '-0.01em' }}>Qarena</p>
            <p className="text-xs" style={{ color: 'var(--text-muted)' }}>Question Bank</p>
          </div>
        </div>

        {treeLoading ? (
          <div className="p-4 flex flex-col gap-2">
            {[1, 2, 3].map(i => <div key={i} className="h-8 shimmer rounded" />)}
          </div>
        ) : (
          <TaxonomyTree
            subjects={subjects}
            selectedTopicId={selectedTopicId}
            selectedSubtopicId={selectedSubtopicId}
            onSelectTopic={(topicId, subjectId) => {
              setSelectedSubjectId(subjectId)
              setSelectedTopicId(topicId)
              setSelectedSubtopicId('')
            }}
            onSelectSubtopic={(subtopicId, topicId, subjectId) => {
              setSelectedSubjectId(subjectId)
              setSelectedTopicId(topicId)
              setSelectedSubtopicId(subtopicId)
            }}
            onAddSubject={() => setSubjectModal(true)}
            onAddTopic={subjectId => setTopicModal(subjectId)}
            onAddSubtopic={(topicId) => setSubtopicModal(topicId)}
            onDeleteSubject={handleDeleteSubject}
            onDeleteTopic={handleDeleteTopic}
            onDeleteSubtopic={handleDeleteSubtopic}
          />
        )}
      </aside>

      {/* ── Main: Question Bank ──────────────────────────────────────────────── */}
      <main className="flex-1 flex flex-col overflow-hidden">
        {/* Top bar */}
        <header
          className="flex items-center gap-3 px-6 py-3 shrink-0"
          style={{ borderBottom: '1px solid var(--border)', background: 'var(--bg-surface)' }}
        >
          <p className="text-sm font-medium" style={{ color: 'var(--text-primary)' }}>
            {contextLabel}
          </p>
          {(selectedTopicId || selectedSubtopicId) && (
            <button
              className="btn-ghost ml-auto"
              onClick={() => { setSelectedTopicId(''); setSelectedSubtopicId('') }}
              style={{ fontSize: '0.78rem' }}
            >
              Clear selection
            </button>
          )}
        </header>

        <div className="flex-1 overflow-y-auto p-6">
          <QuestionBank
            questions={questions}
            loading={questionsLoading}
            filters={filters}
            onFilterChange={(key, value) => setFilters(f => ({ ...f, [key]: value }))}
            onAdd={() => setQModal({ open: true, editing: null })}
            onEdit={q => setQModal({ open: true, editing: q })}
            onDelete={handleDeleteQuestion}
          />
        </div>
      </main>

      {/* ── Modals ────────────────────────────────────────────────────────────── */}

      <QuestionModal
        open={qModal.open}
        initial={qModal.editing}
        subjects={subjects}
        defaultSubjectId={selectedSubjectId}
        defaultTopicId={selectedTopicId}
        defaultSubtopicId={selectedSubtopicId}
        onSave={handleSaveQuestion}
        onClose={() => setQModal({ open: false, editing: null })}
      />

      <NameModal
        title="New Subject"
        label="Subject name"
        placeholder="e.g. Engineering Physics"
        open={subjectModal}
        onSave={handleAddSubject}
        onClose={() => setSubjectModal(false)}
      />

      <NameModal
        title="New Topic"
        label="Topic name"
        placeholder="e.g. Thermodynamics"
        open={!!topicModal}
        onSave={name => handleAddTopic(name, topicModal!)}
        onClose={() => setTopicModal(null)}
      />

      <NameModal
        title="New Subtopic"
        label="Subtopic name"
        placeholder="e.g. Laws of Thermodynamics"
        open={!!subtopicModal}
        onSave={name => handleAddSubtopic(name, subtopicModal!)}
        onClose={() => setSubtopicModal(null)}
      />
    </div>
  )
}
