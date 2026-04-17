'use client'

import { useState, useEffect, useCallback } from 'react'
import { useParams, useRouter } from 'next/navigation'
import { blueprintsApi, subjectsApi, examsApi } from '@/lib/api'
import type { BlueprintFullOut, SubjectNode } from '@/lib/types'

import BlueprintSections from '@/components/BlueprintSections'
import BlueprintPriorities from '@/components/BlueprintPriorities'
import BlueprintConstraints from '@/components/BlueprintConstraints'

export default function BlueprintEditorPage() {
  const params = useParams()
  const router = useRouter()
  const blueprintId = params.id as string

  const [blueprint, setBlueprint] = useState<BlueprintFullOut | null>(null)
  const [subjectTree, setSubjectTree] = useState<SubjectNode | null>(null)
  
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [generating, setGenerating] = useState(false)
  const [error, setError] = useState('')
  
  const [activeTab, setActiveTab] = useState<'sections' | 'priorities' | 'constraints'>('sections')

  // Load Data
  const loadData = useCallback(async () => {
    try {
      const bp = await blueprintsApi.get(blueprintId)
      setBlueprint(bp)
      
      const tree = await subjectsApi.tree(bp.subject_id)
      setSubjectTree(tree)
    } catch (err: any) {
      setError(err.message || 'Failed to load blueprint')
    } finally {
      setLoading(false)
    }
  }, [blueprintId])

  useEffect(() => { loadData() }, [loadData])

  // Save changes via Bulk API
  const handleSave = async (status: 'draft' | 'finalized' = 'draft') => {
    if (!blueprint) return
    setSaving(true)
    setError('')
    try {
      // Re-calculate totals based on sections
      const total_q = blueprint.blueprint_data.sections.reduce((acc, s) => acc + s.count, 0)
      const total_m = blueprint.blueprint_data.sections.reduce((acc, s) => acc + s.count * (s.marks_each || 1), 0)

      const updatePayload = {
        name: blueprint.name,
        status,
        total_questions: total_q,
        total_marks: total_m,
        blueprint_data: blueprint.blueprint_data,
        priorities: blueprint.priorities,
        constraints: blueprint.constraints,
      }

      await blueprintsApi.update(blueprint.id, updatePayload)
      if (status === 'draft') {
        await loadData() // Refresh
      } else {
        // Optimistically update status
        setBlueprint(prev => prev ? { ...prev, status: 'finalized' } : null)
      }
    } catch (err: any) {
      setError(err.message || 'Save failed')
    } finally {
      setSaving(false)
    }
  }

  const handleGenerateExam = async () => {
    if (!blueprint) return
    setGenerating(true)
    setError('')
    try {
      // Auto-save any pending priority/constraint edits before generating
      await handleSave('finalized')
      
      const exam = await examsApi.generate(blueprint.id)
      router.push(`/exams/${exam.id}`)
    } catch (err: any) {
      setError(err.message || 'Exam generation failed')
      setGenerating(false)
    }
  }

  // Update Helpers
  const updateBlueprint = (updates: Partial<BlueprintFullOut>) => {
    setBlueprint(prev => prev ? { ...prev, ...updates } : null)
  }

  if (loading) return <div className="p-8 text-muted">Loading blueprint editor…</div>
  if (error && !blueprint) return <div className="p-8 text-danger">{error}</div>
  if (!blueprint || !subjectTree) return null

  // Computed display stats
  const calculatedQuestions = blueprint.blueprint_data.sections.reduce((acc, s) => acc + s.count, 0)
  const calculatedMarks = blueprint.blueprint_data.sections.reduce((acc, s) => acc + s.count * (s.marks_each || 1), 0)

  return (
    <div className="flex flex-col h-screen bg-[var(--bg-base)]">
      {/* Header */}
      <header className="flex items-center px-6 py-4 bg-[var(--bg-surface)] border-b border-[var(--border)] shrink-0 gap-4">
        <button onClick={() => router.back()} className="text-muted hover:text-primary transition-colors text-xl leading-none">
          ←
        </button>
        <div className="flex-1">
          <input 
            className="font-bold text-lg text-primary bg-transparent border-none outline-none focus:underline w-full max-w-sm"
            value={blueprint.name}
            onChange={e => updateBlueprint({ name: e.target.value })}
            placeholder="Blueprint Name"
          />
          <p className="text-xs text-muted mt-1 flex gap-3">
            <span>Subject: {subjectTree.name}</span>
            <span>Status: <span className="uppercase text-[var(--accent)] font-semibold">{blueprint.status}</span></span>
          </p>
        </div>

        <div className="flex items-center gap-3">
          {error && <span className="text-xs text-danger max-w-sm truncate">{error}</span>}
          {blueprint.status !== 'finalized' && (
            <button className="btn-ghost" onClick={() => handleSave('draft')} disabled={saving || generating}>
              {saving ? 'Saving…' : 'Save Draft'}
            </button>
          )}
          {blueprint.status === 'finalized' ? (
            <button className="btn-accent" onClick={handleGenerateExam} disabled={saving || generating}>
              {generating ? 'Generating matching engine…' : 'Generate Exam Paper ✨'}
            </button>
          ) : (
            <button className="btn-accent" onClick={() => handleSave('finalized')} disabled={saving || generating}>
              Finalize Blueprint
            </button>
          )}
        </div>
      </header>

      {/* Main Workspace */}
      <div className="flex flex-1 overflow-hidden">
        
        {/* Left Nav / Stats */}
        <aside className="w-64 bg-[var(--bg-surface)] border-r border-[var(--border)] flex flex-col shrink-0">
          <div className="p-5 border-b border-[var(--border)]">
            <h3 className="text-xs font-semibold text-muted uppercase tracking-wider mb-4">Summary</h3>
            <div className="grid grid-cols-2 gap-4">
              <div className="flex flex-col">
                <span className="text-2xl font-bold text-accent">{calculatedMarks}</span>
                <span className="text-xs text-secondary">Total Marks</span>
              </div>
              <div className="flex flex-col">
                <span className="text-2xl font-bold text-primary">{calculatedQuestions}</span>
                <span className="text-xs text-secondary">Questions</span>
              </div>
            </div>
          </div>

          <nav className="flex flex-col p-2 gap-1 flex-1">
            <button 
              className={`text-sm text-left px-4 py-2 rounded-md transition-colors ${activeTab === 'sections' ? 'bg-[var(--accent-dim)] text-accent font-medium' : 'text-secondary hover:bg-[var(--bg-elevated)]'}`}
              onClick={() => setActiveTab('sections')}
            >
              1. Sections
            </button>
            <button 
              className={`text-sm text-left px-4 py-2 rounded-md transition-colors ${activeTab === 'priorities' ? 'bg-[var(--accent-dim)] text-accent font-medium' : 'text-secondary hover:bg-[var(--bg-elevated)]'}`}
              onClick={() => setActiveTab('priorities')}
            >
              2. Subtopic Priorities
            </button>
            <button 
              className={`text-sm text-left px-4 py-2 rounded-md transition-colors ${activeTab === 'constraints' ? 'bg-[var(--accent-dim)] text-accent font-medium' : 'text-secondary hover:bg-[var(--bg-elevated)]'}`}
              onClick={() => setActiveTab('constraints')}
            >
              3. Constraints
            </button>
          </nav>
        </aside>

        {/* Editor Area */}
        <main className="flex-1 overflow-y-auto p-8 relative">
          <div className="max-w-4xl mx-auto flex flex-col gap-6 fade-in">
            {activeTab === 'sections' && (
              <>
                <div className="mb-4">
                  <h2 className="text-xl font-bold text-primary">Sections & Structure</h2>
                  <p className="text-sm text-muted">Define the sections of your exam, mandatory questions, and scoring.</p>
                </div>
                <BlueprintSections 
                  sections={blueprint.blueprint_data.sections} 
                  onChange={secs => updateBlueprint({ blueprint_data: { ...blueprint.blueprint_data, sections: secs } })}
                />
              </>
            )}

            {activeTab === 'priorities' && (
              <>
                <div className="mb-4">
                  <h2 className="text-xl font-bold text-primary">Subtopic Priorities</h2>
                  <p className="text-sm text-muted">Drag to sort topic importance. Set weights to bias the selection engine. Set limits to constrain ranges.</p>
                </div>
                <BlueprintPriorities 
                  priorities={blueprint.priorities}
                  subjectTree={subjectTree}
                  onChange={p => updateBlueprint({ priorities: p })}
                />
              </>
            )}

            {activeTab === 'constraints' && (
              <>
                <div className="mb-4">
                  <h2 className="text-xl font-bold text-primary">Absolute Constraints</h2>
                  <p className="text-sm text-muted">Strict rules that the AI must follow when generating or selecting questions.</p>
                </div>
                <BlueprintConstraints 
                  constraints={blueprint.constraints}
                  subjectTree={subjectTree}
                  onChange={c => updateBlueprint({ constraints: c })}
                />
              </>
            )}
          </div>
        </main>

      </div>
    </div>
  )
}
