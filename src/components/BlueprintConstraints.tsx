'use client'

import React, { useState } from 'react'
import type { ConstraintRule, SubjectNode } from '@/lib/types'

interface Props {
  constraints: ConstraintRule[]
  subjectTree: SubjectNode
  onChange: (constraints: ConstraintRule[]) => void
}

export default function BlueprintConstraints({ constraints, subjectTree, onChange }: Props) {
  const [newConstraint, setNewConstraint] = useState<Partial<ConstraintRule>>({
    constraint_type: 'must_include',
    target_type: 'topic'
  })

  // Build flattened options for dropdowns
  const topicOptions = subjectTree.topics.map(t => ({ id: t.id, name: t.name, label: `Topic: ${t.name}` }))
  const subtopicOptions = subjectTree.topics.flatMap(t => 
    t.subtopics.map(s => ({ id: s.id, name: s.name, label: `Subtopic: ${t.name} › ${s.name}` }))
  )
  
  // For tags, we'd ideally have a global tag list, but for now we accept a string input for 'tag'
  // Actually, target_id is a UUID, so tags need an ID. 
  // Wait, if target_type is 'tag', target_id must be a UUID matching tags table.
  // We will restrict the builder to just topics and subtopics for now to keep it simple,
  // or allow tag input if we fetch tags. Let's stick to Topic/Subtopic to be safe.
  
  const handleAdd = () => {
    if (!newConstraint.target_id) return
    const rule: ConstraintRule = {
      constraint_type: newConstraint.constraint_type as 'must_include' | 'must_exclude',
      target_type: newConstraint.target_type as 'topic' | 'subtopic',
      target_id: newConstraint.target_id,
      reason: newConstraint.reason || null
    }
    onChange([...constraints, rule])
    setNewConstraint({ constraint_type: 'must_include', target_type: 'topic', target_id: '' })
  }

  const handleRemove = (index: number) => {
    const updated = [...constraints]
    updated.splice(index, 1)
    onChange(updated)
  }

  const lookupName = (type: string, id: string) => {
    if (type === 'topic') return topicOptions.find(t => t.id === id)?.label || 'Unknown Topic'
    if (type === 'subtopic') return subtopicOptions.find(s => s.id === id)?.label || 'Unknown Subtopic'
    return id
  }

  const renderTargetOptions = () => {
    if (newConstraint.target_type === 'topic') {
      return (
        <select 
          className="select"
          value={newConstraint.target_id || ''}
          onChange={e => setNewConstraint({ ...newConstraint, target_id: e.target.value })}
        >
          <option value="">Select Topic…</option>
          {topicOptions.map(t => <option key={t.id} value={t.id}>{t.name}</option>)}
        </select>
      )
    }
    if (newConstraint.target_type === 'subtopic') {
      return (
        <select 
          className="select"
          value={newConstraint.target_id || ''}
          onChange={e => setNewConstraint({ ...newConstraint, target_id: e.target.value })}
        >
          <option value="">Select Subtopic…</option>
          {subtopicOptions.map(t => <option key={t.id} value={t.id}>{t.label}</option>)}
        </select>
      )
    }
    return null
  }

  return (
    <div className="flex flex-col gap-6">
      {/* List Existing Constraints */}
      <div className="flex flex-col gap-2">
        {constraints.length === 0 && (
          <p className="text-sm text-muted italic">No constraints added.</p>
        )}
        {constraints.map((c, idx) => (
          <div key={idx} className="flex flex-wrap items-center gap-3 p-3 rounded-md surface fade-in">
            <span className={`badge ${c.constraint_type.includes('include') ? 'badge-info' : 'badge-danger'}`}>
              {c.constraint_type.replace('_', ' ').toUpperCase()}
            </span>
            <span className="text-sm font-medium text-primary">
              {lookupName(c.target_type, c.target_id)}
            </span>
            {c.reason && <span className="text-xs text-muted max-w-sm truncate ml-2">Reason: {c.reason}</span>}
            <button 
              className="btn-danger ml-auto"
              onClick={() => handleRemove(idx)}
            >
              Remove
            </button>
          </div>
        ))}
      </div>

      <hr className="border-[var(--border)]" />

      {/* Add New Constraint */}
      <div className="flex flex-col gap-3 rounded-lg p-4 bg-[var(--bg-elevated)] border border-[var(--border)]">
        <h3 className="text-sm font-semibold text-primary">Add Constraint</h3>
        <div className="flex flex-wrap gap-3">
          <div className="w-1/4">
            <label className="label">Type</label>
            <select 
              className="select"
              value={newConstraint.constraint_type}
              onChange={e => setNewConstraint({ ...newConstraint, constraint_type: e.target.value as any })}
            >
              <option value="must_include">Must Include</option>
              <option value="must_exclude">Must Exclude</option>
            </select>
          </div>
          <div className="w-1/4">
            <label className="label">Target Type</label>
            <select 
              className="select"
              value={newConstraint.target_type}
              onChange={e => setNewConstraint({ ...newConstraint, target_type: e.target.value as any, target_id: '' })}
            >
              <option value="topic">Topic</option>
              <option value="subtopic">Subtopic</option>
            </select>
          </div>
          <div className="flex-1">
            <label className="label">Target</label>
            {renderTargetOptions()}
          </div>
        </div>
        
        <div className="flex gap-3 items-end">
          <div className="flex-1">
            <label className="label">Reason (Optional)</label>
            <input 
              className="input" 
              placeholder="e.g. Mandatory requirement from syllabus"
              value={newConstraint.reason || ''}
              onChange={e => setNewConstraint({ ...newConstraint, reason: e.target.value })}
            />
          </div>
          <button 
            className="btn-accent"
            disabled={!newConstraint.target_id}
            onClick={handleAdd}
          >
            + Add
          </button>
        </div>
      </div>
    </div>
  )
}
