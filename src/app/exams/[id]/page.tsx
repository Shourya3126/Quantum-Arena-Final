'use client'

import { useState, useEffect, useCallback } from 'react'
import { useParams, useRouter } from 'next/navigation'
import { examsApi, blueprintsApi } from '@/lib/api'
import type { ExamFullOut, BlueprintFullOut, Question } from '@/lib/types'

export default function ExamPaperPage() {
  const params = useParams()
  const router = useRouter()
  const examId = params.id as string

  const [exam, setExam] = useState<ExamFullOut | null>(null)
  const [blueprint, setBlueprint] = useState<BlueprintFullOut | null>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [actingOn, setActingOn] = useState<string | null>(null)

  const loadData = useCallback(async () => {
    try {
      const e = await examsApi.get(examId)
      setExam(e)
      
      const bp = await blueprintsApi.get(e.blueprint_id)
      setBlueprint(bp)
    } catch (err: any) {
      setError(err.message || 'Failed to load exam paper')
    } finally {
      setLoading(false)
    }
  }, [examId])

  useEffect(() => { loadData() }, [loadData])

  if (loading) return <div className="p-8 text-muted">Generating Exam Paper…</div>
  if (error) return <div className="p-8 text-danger">{error}</div>
  if (!exam || !blueprint) return null

  // Helper mapping 
  const sectionMap = new Map(blueprint.blueprint_data.sections.map(s => [s.id, s]))

  const handlePrint = () => {
    window.print()
  }

  const handleAction = async (action: 'replace' | 'regenerate' | 'delete', sectionId: string, questionId: string) => {
    if (actingOn) return
    if (action === 'delete' && !confirm('Are you sure you want to remove this question?')) return
    
    setActingOn(questionId)
    setError('')
    try {
      if (action === 'replace') {
        await examsApi.replaceQuestion(exam.id, sectionId, questionId)
      } else if (action === 'regenerate') {
        await examsApi.regenerateQuestion(exam.id, sectionId, questionId)
      } else if (action === 'delete') {
        await examsApi.deleteQuestion(exam.id, sectionId, questionId)
      }
      await loadData() // Refresh view
    } catch (err: any) {
      setError(err.message || `Failed to ${action} question`)
    } finally {
      setActingOn(null)
    }
  }

  const handleExport = (format: 'pdf' | 'docx') => {
    window.location.href = `http://localhost:8000/api/exams/${exam?.id}/export?format=${format}`
  }

  const [feedbackState, setFeedbackState] = useState<Record<string, boolean>>({})

  const handleFeedback = async (questionId: string, rating: number, flag?: string) => {
    if (!exam) return
    try {
      await examsApi.submitFeedback(exam.id, questionId, rating, flag)
      setFeedbackState(prev => ({...prev, [questionId]: true}))
    } catch (err: any) {
      setError(err.message || 'Failed to submit feedback')
    }
  }

  return (
    <div className="flex flex-col h-screen overflow-hidden bg-[var(--bg-base)]">
      {/* Top action bar (hidden in print) */}
      <div className="print:hidden h-14 bg-[var(--bg-surface)] border-b border-[var(--border)] flex items-center justify-between px-6 shrink-0 z-10 w-full">
        <div>
          <h1 className="font-bold text-primary">Exam Paper Review</h1>
          <p className="text-xs text-secondary hidden sm:block">Deterministic Generation: <span className="text-accent">{exam?.id.split('-').pop()}</span></p>
        </div>
        <div className="flex gap-3">
          <button className="btn btn-secondary text-sm px-3 shadow-sm hover:border-accent" onClick={() => handleExport('docx')}>
            ⬇️ MS Word (.docx)
          </button>
          <button className="btn btn-secondary text-sm px-3 shadow-sm hover:border-accent" onClick={() => handleExport('pdf')}>
            ⬇️ Download PDF
          </button>
          <button className="btn btn-primary text-sm px-4 shadow-sm group" onClick={handlePrint}>
            <span className="hidden sm:inline">Print via Browser</span>
            <span className="sm:hidden">Print</span>
            <kbd className="hidden lg:inline-block ml-2 opacity-50 bg-black/20 px-1.5 rounded text-[10px]">Ctrl+P</kbd>
          </button>
        </div>
      </div>

      {/* Actual Paper (scrollable normally, full height in print) */}
      <main className="flex-1 overflow-y-auto p-4 md:p-8 flex justify-center print:overflow-visible print:p-0">
        <div className="bg-[var(--bg-surface)] w-full max-w-4xl p-8 md:p-12 shadow-lg min-h-full print:shadow-none print:w-full print:max-w-none print:p-8">
          
          {/* Paper Header */}
          <div className="text-center mb-10 pb-6 border-b-2 border-primary">
            <h1 className="text-2xl font-bold uppercase text-primary tracking-wider">{blueprint.name}</h1>
            <div className="flex justify-between items-center mt-6 font-medium text-sm text-primary">
              <p>Total Marks: {blueprint.total_marks}</p>
              <p>Duration: {blueprint.total_questions * 2} Mins</p>
            </div>
            <p className="mt-4 text-xs italic text-secondary font-mono">Exam ID: {exam.id}</p>
          </div>

          {/* Sections */}
          <div className="flex flex-col gap-10">
            {exam.hydrated_sections.map((secData, sIdx) => {
              const secInfo = sectionMap.get(secData.section_id)
              if (!secInfo) return null

              return (
                <div key={secData.section_id} className="flex flex-col gap-5">
                  {/* Section Title */}
                  <div className="flex flex-col gap-1 mb-2">
                    <h3 className="text-lg font-bold text-primary font-serif">
                      SECTION {String.fromCharCode(65 + sIdx)}: {secInfo.name}
                    </h3>
                    {secInfo.description && (
                      <p className="text-sm font-medium italic text-secondary">
                        {secInfo.description} (Attempt {secInfo.attempt_count || secInfo.count} out of {secInfo.count} questions. Each carries {secInfo.marks_each} mark[s].)
                      </p>
                    )}
                  </div>

                  {/* Questions in Section */}
                  <div className="flex flex-col gap-6 pl-2">
                    {secData.questions.map((q: any, qIdx: number) => {
                      const isActing = actingOn === q.id
                      const isGenerated = q.is_generated
                      const isLowConfidence = q.metadata?.confidence_score && q.metadata.confidence_score < 70
                      
                      return (
                      <div key={q.id} className={`flex gap-4 p-3 rounded-lg border transition-all ${isActing ? 'opacity-50' : ''} ${isGenerated ? 'border-accent/30 bg-[var(--bg-elevated)]' : 'border-transparent'}`}>
                        <span className="font-bold text-primary w-6 shrink-0 font-serif text-right mt-0.5">
                          {qIdx + 1}.
                        </span>
                        <div className="flex-1 flex flex-col gap-2">
                          
                          {/* Top Badges */}
                          <div className="print:hidden flex items-center justify-between mb-1">
                            <div className="flex gap-2">
                              {isGenerated && (
                                <span className="badge badge-accent bg-[var(--accent-dim)] text-[0.6rem] font-bold">
                                  ✨ AI GENERATED
                                </span>
                              )}
                              {q.is_ai_replaced && (
                                <span className="badge badge-info bg-[var(--info-dim)] text-[0.6rem] font-bold">
                                  MANUAL REPLACEMENT
                                </span>
                              )}
                              {q.metadata?.confidence_score !== undefined && (
                                <span className={`badge ${isLowConfidence ? 'badge-danger' : 'badge-success'} text-[0.6rem] font-bold`}>
                                  CONF: {q.metadata.confidence_score}%
                                </span>
                              )}
                            </div>
                            
                            {/* Editor Actions */}
                            <div className="flex items-center gap-1 opacity-0 hover:opacity-100 group-hover:opacity-100 transition-opacity">
                              <button 
                                className="px-2 py-1 text-[0.7rem] rounded hover:bg-[var(--bg-surface)] text-secondary"
                                onClick={() => handleAction('replace', secData.section_id, q.id)}
                                disabled={!!actingOn}
                              >
                                ⟳ Next Match
                              </button>
                              <button 
                                className="px-2 py-1 text-[0.7rem] rounded hover:bg-[var(--bg-surface)] text-accent font-medium"
                                onClick={() => handleAction('regenerate', secData.section_id, q.id)}
                                disabled={!!actingOn}
                              >
                                ✨ Regenerate Slot
                              </button>
                              <button 
                                className="px-2 py-1 text-[0.7rem] rounded hover:bg-red-500/10 text-red-500"
                                onClick={() => handleAction('delete', secData.section_id, q.id)}
                                disabled={!!actingOn}
                              >
                                🗑️ Drop
                              </button>
                            </div>
                          </div>

                          <p className="text-primary text-[0.95rem] whitespace-pre-wrap font-serif leading-relaxed">
                            {q.question_text}
                          </p>
                          {/* Tags / Metadata (hidden in print, shown in dev) */}
                          <div className="print:hidden flex flex-wrap items-center gap-2 mt-2 opacity-50 text-[0.65rem] font-mono">
                            <span className="bg-[var(--bg-elevated)] px-1.5 py-0.5 rounded text-secondary border border-[var(--border)]">
                              Diff: {q.difficulty}
                            </span>
                            <span className="bg-[var(--bg-elevated)] px-1.5 py-0.5 rounded text-secondary border border-[var(--border)]">
                              BT: {q.bt_level}
                            </span>
                            <span className="bg-[var(--bg-elevated)] px-1.5 py-0.5 rounded text-secondary border border-[var(--border)]">
                              Used: {q.times_asked}
                            </span>
                            <span className="bg-[var(--bg-elevated)] px-1.5 py-0.5 rounded text-secondary border border-[var(--border)]" title="Deterministic Match Score">
                              Score: {q.selection_score?.toFixed(1) || '0.0'}
                            </span>
                            {/* Feedback Block */}
                            {feedbackState[q.id] ? (
                              <span className="text-success ml-2">✓ Feedback saved</span>
                            ) : (
                              <div className="ml-2 flex items-center gap-1">
                                <span className="text-[0.6rem] uppercase tracking-wider opacity-60">Rate:</span>
                                {[1,2,3,4,5].map(star => (
                                  <button key={star} className="text-secondary hover:text-yellow-500 hover:scale-125 transition-all outline-none" onClick={() => handleFeedback(q.id, star)}>★</button>
                                ))}
                                <select 
                                  className="ml-2 bg-[var(--bg-elevated)] border border-[var(--border)] rounded px-1 outline-none text-[0.6rem] text-secondary cursor-pointer"
                                  onChange={(e) => {
                                    if(e.target.value) handleFeedback(q.id, 1, e.target.value)
                                  }}
                                  defaultValue=""
                                >
                                  <option value="" disabled>Flag Issue...</option>
                                  <option value="ambiguous">Ambiguous Label</option>
                                  <option value="incorrect">Factually Incorrect</option>
                                  <option value="too_hard">Exceeds Syllabus</option>
                                </select>
                              </div>
                            )}
                            <span className="ml-auto flex gap-1">
                              {q.tags.map((t: any) => (
                                <span key={t.id} className="text-accent">#{t.name || t}</span>
                              ))}
                            </span>
                          </div>
                        </div>
                        <div className="shrink-0 w-12 text-right">
                          <span className="font-bold text-primary text-sm font-serif">
                            [{q.marks}]
                          </span>
                        </div>
                      </div>
                    )})}
                  </div>

                </div>
              )
            })}
          </div>

          <div className="text-center mt-20 text-xs font-bold uppercase tracking-widest text-secondary opacity-50">
            --- End of Paper ---
          </div>
        </div>
      </main>

    </div>
  )
}
