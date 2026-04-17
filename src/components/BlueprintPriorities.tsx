'use client'

import React from 'react'
import {
  DndContext,
  closestCenter,
  KeyboardSensor,
  PointerSensor,
  useSensor,
  useSensors,
  DragEndEvent
} from '@dnd-kit/core'
import {
  arrayMove,
  SortableContext,
  sortableKeyboardCoordinates,
  verticalListSortingStrategy,
  useSortable
} from '@dnd-kit/sortable'
import { CSS } from '@dnd-kit/utilities'

import type { SubtopicPriorityRule, SubjectNode } from '@/lib/types'

interface SortableItemProps {
  priority: SubtopicPriorityRule
  subtopicName: string
  topicName: string
  onChange: (updates: Partial<SubtopicPriorityRule>) => void
}

function SortableItem({ priority, subtopicName, topicName, onChange }: SortableItemProps) {
  const { attributes, listeners, setNodeRef, transform, transition, isDragging } = useSortable({ id: priority.subtopic_id })

  const style = {
    transform: CSS.Transform.toString(transform),
    transition,
    zIndex: isDragging ? 10 : 1,
    boxShadow: isDragging ? 'var(--shadow-lg)' : 'none',
  }

  return (
    <div
      ref={setNodeRef}
      style={style}
      className={`flex items-center gap-4 p-3 rounded-lg border ${isDragging ? 'border-[var(--accent)] bg-[var(--bg-elevated)]' : 'border-[var(--border)] bg-[var(--bg-surface)]'}`}
    >
      <div {...attributes} {...listeners} className="cursor-grab text-muted px-1">
        ⋮⋮
      </div>
      
      <div className="flex-1 min-w-0">
        <p className="text-sm font-medium truncate text-primary">{subtopicName}</p>
        <p className="text-xs truncate text-muted">{topicName}</p>
      </div>

      <div className="flex items-center gap-4 shrink-0">
        {/* Priority Weight Slider */}
        <div className="flex items-center gap-2">
          <label className="text-xs text-secondary">Weight:</label>
          <input 
            type="range" 
            min="0" max="5" step="0.5" 
            value={priority.priority_weight}
            onChange={e => onChange({ priority_weight: parseFloat(e.target.value) })}
            className="w-24 accent-[var(--accent)]"
          />
          <span className="text-xs w-6 text-right font-mono text-accent">
            {priority.priority_weight.toFixed(1)}
          </span>
        </div>

        {/* Min/Max Questions */}
        <div className="flex items-center gap-2">
          <label className="text-xs text-secondary">Min:</label>
          <input
            type="number" min="0" max="100"
            className="input w-16 text-center text-xs py-1"
            value={priority.min_questions}
            onChange={e => onChange({ min_questions: parseInt(e.target.value) || 0 })}
          />
        </div>
        <div className="flex items-center gap-2">
          <label className="text-xs text-secondary">Max:</label>
          <input
            type="number" min="0" max="100"
            className="input w-16 text-center text-xs py-1"
            placeholder="∞"
            value={priority.max_questions ?? ''}
            onChange={e => onChange({ max_questions: e.target.value ? parseInt(e.target.value) : null })}
          />
        </div>
      </div>
    </div>
  )
}

interface Props {
  priorities: SubtopicPriorityRule[]
  subjectTree: SubjectNode
  onChange: (priorities: SubtopicPriorityRule[]) => void
}

export default function BlueprintPriorities({ priorities, subjectTree, onChange }: Props) {
  const sensors = useSensors(
    useSensor(PointerSensor),
    useSensor(KeyboardSensor, {
      coordinateGetter: sortableKeyboardCoordinates,
    })
  )

  const handleDragEnd = (event: DragEndEvent) => {
    const { active, over } = event
    if (over && active.id !== over.id) {
      const oldIndex = priorities.findIndex(p => p.subtopic_id === active.id)
      const newIndex = priorities.findIndex(p => p.subtopic_id === over.id)
      
      const moved = arrayMove(priorities, oldIndex, newIndex)
      // Update sort_order implicitly
      const updated = moved.map((p, idx) => ({ ...p, sort_order: idx }))
      onChange(updated)
    }
  }

  const updateItem = (id: string, updates: Partial<SubtopicPriorityRule>) => {
    onChange(priorities.map(p => p.subtopic_id === id ? { ...p, ...updates } : p))
  }

  // Precompute name lookup dictionary
  const nameLookup: Record<string, { sub: string, top: string }> = {}
  subjectTree.topics.forEach(t => {
    t.subtopics.forEach(s => {
      nameLookup[s.id] = { sub: s.name, top: t.name }
    })
  })

  // Ensure priorities are sorted by sort_order
  const sorted = [...priorities].sort((a, b) => a.sort_order - b.sort_order)

  return (
    <div className="flex flex-col gap-3">
      <DndContext sensors={sensors} collisionDetection={closestCenter} onDragEnd={handleDragEnd}>
        <SortableContext items={sorted.map(p => p.subtopic_id)} strategy={verticalListSortingStrategy}>
          {sorted.map(p => {
            const names = nameLookup[p.subtopic_id] || { sub: 'Unknown Subtopic', top: 'Unknown Topic' }
            return (
              <SortableItem
                key={p.subtopic_id}
                priority={p}
                subtopicName={names.sub}
                topicName={names.top}
                onChange={(updates) => updateItem(p.subtopic_id, updates)}
              />
            )
          })}
        </SortableContext>
      </DndContext>
    </div>
  )
}
