'use client'

import React from 'react'
import type { SectionConfig, QuestionType } from '@/lib/types'

interface Props {
  sections: SectionConfig[]
  onChange: (sections: SectionConfig[]) => void
}

export default function BlueprintSections({ sections, onChange }: Props) {
  
  const updateSection = (index: number, updates: Partial<SectionConfig>) => {
    const next = [...sections]
    next[index] = { ...next[index], ...updates }
    onChange(next)
  }

  const handleAdd = () => {
    const newSec: SectionConfig = {
      id: `sec_${Date.now()}`,
      name: `Section ${String.fromCharCode(65 + sections.length)}`,
      description: null,
      question_type: 'mixed',
      count: 5,
      marks_each: 2,
      attempt_count: 5
    }
    onChange([...sections, newSec])
  }

  const handleRemove = (index: number) => {
    const next = [...sections]
    next.splice(index, 1)
    onChange(next)
  }

  return (
    <div className="flex flex-col gap-4">
      {sections.map((sec, idx) => (
        <div key={sec.id} className="p-4 rounded-lg bg-[var(--bg-elevated)] border border-[var(--border)] flex flex-col gap-4 fade-in">
          <div className="flex items-center justify-between">
            <input 
              className="font-semibold text-[var(--accent)] bg-transparent border-none outline-none text-base w-48 focus:underline"
              value={sec.name}
              onChange={e => updateSection(idx, { name: e.target.value })}
            />
            <button className="btn-danger" onClick={() => handleRemove(idx)}>Remove Section</button>
          </div>

          <div className="grid grid-cols-4 gap-4">
            <div className="col-span-1">
              <label className="label">Question Type</label>
              <select 
                className="select" 
                value={sec.question_type} 
                onChange={e => updateSection(idx, { question_type: e.target.value as QuestionType | 'mixed' })}
              >
                <option value="mcq">MCQ</option>
                <option value="subjective">Subjective</option>
                <option value="numerical">Numerical</option>
                <option value="mixed">Mixed</option>
              </select>
            </div>
            <div className="col-span-1">
              <label className="label">Total Questions</label>
              <input 
                type="number" min="1" 
                className="input" 
                value={sec.count} 
                onChange={e => updateSection(idx, { count: parseInt(e.target.value) || 1, attempt_count: parseInt(e.target.value) || 1 })}
              />
            </div>
            <div className="col-span-1">
              <label className="label">Attempt Allowed</label>
              <input 
                type="number" min="1" max={sec.count}
                className="input" 
                value={sec.attempt_count || sec.count} 
                onChange={e => updateSection(idx, { attempt_count: parseInt(e.target.value) || 1 })}
              />
            </div>
            <div className="col-span-1">
              <label className="label">Marks Each</label>
              <input 
                type="number" min="1" 
                className="input" 
                value={sec.marks_each || 1} 
                onChange={e => updateSection(idx, { marks_each: parseInt(e.target.value) || null })}
              />
            </div>
          </div>
          
          <div>
            <label className="label">Description (Optional)</label>
            <input 
              className="input" 
              placeholder="e.g. Answer any 5 out of 7 questions."
              value={sec.description || ''} 
              onChange={e => updateSection(idx, { description: e.target.value || null })}
            />
          </div>
        </div>
      ))}
      
      <button 
        className="btn-ghost flex items-center justify-center py-3 border-dashed"
        onClick={handleAdd}
      >
        + Add New Section
      </button>
    </div>
  )
}
