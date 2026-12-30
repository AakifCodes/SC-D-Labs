import React, { useEffect, useState } from 'react'
import { Plus, Pencil, Trash2, CalendarClock, Users } from 'lucide-react'
import { instructorApi, timeSlotApi, extractErrorMessage } from '../services/api'
import {
  PageHeader,
  Modal,
  ConfirmDialog,
  LoadingSpinner,
  EmptyState,
  Badge,
} from '../components/UI'
import { WEEKDAY_ORDER } from '../utils/formatters'
import { useToast } from '../context/ToastContext'

const EMPTY_FORM = {
  employee_code: '',
  name: '',
  email: '',
  department: 'Software Engineering',
  max_daily_hours: 6,
}

export default function Instructors() {
  const [instructors, setInstructors] = useState([])
  const [slots, setSlots] = useState([])
  const [loading, setLoading] = useState(true)
  const [modalOpen, setModalOpen] = useState(false)
  const [availModal, setAvailModal] = useState(null)
  const [availMap, setAvailMap] = useState({}) // slotId -> 'available' | 'preferred' | 'unavailable'
  const [editing, setEditing] = useState(null)
  const [form, setForm] = useState(EMPTY_FORM)
  const [saving, setSaving] = useState(false)
  const [confirmDelete, setConfirmDelete] = useState(null)
  const toast = useToast()

  const loadAll = async () => {
    try {
      const [i, t] = await Promise.all([instructorApi.list(), timeSlotApi.list()])
      setInstructors(i)
      setSlots(t)
    } catch (err) {
      toast.error(extractErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadAll()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const openCreate = () => {
    setEditing(null)
    setForm(EMPTY_FORM)
    setModalOpen(true)
  }

  const openEdit = (ins) => {
    setEditing(ins)
    setForm({
      employee_code: ins.employee_code,
      name: ins.name,
      email: ins.email || '',
      department: ins.department,
      max_daily_hours: ins.max_daily_hours,
    })
    setModalOpen(true)
  }

  const openAvailability = (ins) => {
    const map = {}
    slots.filter((s) => !s.is_break).forEach((s) => {
      map[s.id] = 'available'
    })
    ;(ins.availability_rules || []).forEach((r) => {
      if (!r.is_available) map[r.time_slot_id] = 'unavailable'
      else if (r.is_preferred) map[r.time_slot_id] = 'preferred'
    })
    setAvailMap(map)
    setAvailModal(ins)
  }

  const cycleState = (slotId) => {
    setAvailMap((prev) => {
      const cur = prev[slotId] || 'available'
      const next =
        cur === 'available' ? 'preferred' : cur === 'preferred' ? 'unavailable' : 'available'
      return { ...prev, [slotId]: next }
    })
  }

  const saveAvailability = async () => {
    if (!availModal) return
    setSaving(true)
    try {
      const rules = Object.entries(availMap).map(([id, state]) => ({
        time_slot_id: Number(id),
        is_available: state !== 'unavailable',
        is_preferred: state === 'preferred',
      }))
      await instructorApi.updateAvailability(availModal.id, rules)
      toast.success(`Saved availability for ${availModal.name}.`)
      setAvailModal(null)
      await loadAll()
    } catch (err) {
      toast.error(extractErrorMessage(err))
    } finally {
      setSaving(false)
    }
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setSaving(true)
    try {
      const payload = {
        ...form,
        email: form.email.trim() || null,
        max_daily_hours: Number(form.max_daily_hours),
      }
      if (editing) {
        await instructorApi.update(editing.id, payload)
        toast.success(`Updated instructor ${payload.name}.`)
      } else {
        await instructorApi.create(payload)
        toast.success(`Added instructor ${payload.name}.`)
      }
      setModalOpen(false)
      await loadAll()
    } catch (err) {
      toast.error(extractErrorMessage(err))
    } finally {
      setSaving(false)
    }
  }

  const handleDelete = async () => {
    if (!confirmDelete) return
    try {
      await instructorApi.remove(confirmDelete.id)
      toast.success(`Removed ${confirmDelete.name}.`)
      setConfirmDelete(null)
      await loadAll()
    } catch (err) {
      toast.error(extractErrorMessage(err))
      setConfirmDelete(null)
    }
  }

  if (loading) return <LoadingSpinner label="Loading instructors..." />

  const activeSlots = slots.filter((s) => !s.is_break)
  const days = [...new Set(activeSlots.map((s) => s.day))].sort(
    (a, b) => (WEEKDAY_ORDER[a] ?? 99) - (WEEKDAY_ORDER[b] ?? 99)
  )
  const timeLabels = [...new Set(activeSlots.map((s) => `${s.start_time}-${s.end_time}`))].sort()

  return (
    <div>
      <PageHeader
        title="Instructors"
        description="Manage faculty profiles, assigned courses, unavailable slots (Constraint 4), and preferred teaching windows."
        actions={
          <button onClick={openCreate} className="btn-primary">
            <Plus className="w-4 h-4" /> Add Instructor
          </button>
        }
      />

      {instructors.length === 0 ? (
        <EmptyState
          icon={Users}
          title="No instructors added"
          description="Add faculty members and configure their weekly availability."
          action={
            <button onClick={openCreate} className="btn-primary">
              <Plus className="w-4 h-4" /> Add Instructor
            </button>
          }
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
          {instructors.map((ins) => (
            <div key={ins.id} className="card p-5 flex flex-col justify-between gap-4">
              <div>
                <div className="flex items-start justify-between gap-2">
                  <div>
                    <p className="text-xs font-semibold text-brand-600">{ins.employee_code}</p>
                    <h3 className="text-base font-bold text-slate-900">{ins.name}</h3>
                    <p className="text-xs text-slate-500">{ins.department}</p>
                  </div>
                  <div className="flex gap-1">
                    <button
                      onClick={() => openEdit(ins)}
                      className="p-1.5 rounded-lg text-slate-400 hover:bg-slate-100 hover:text-brand-600"
                      aria-label={`Edit ${ins.name}`}
                    >
                      <Pencil className="w-4 h-4" />
                    </button>
                    <button
                      onClick={() => setConfirmDelete(ins)}
                      className="p-1.5 rounded-lg text-slate-400 hover:bg-red-50 hover:text-red-600"
                      aria-label={`Delete ${ins.name}`}
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </div>

                <div className="mt-3 flex flex-wrap gap-1.5">
                  <Badge className="bg-emerald-50 text-emerald-700 border-emerald-200">
                    {ins.preferred_slot_count} preferred
                  </Badge>
                  <Badge className="bg-red-50 text-red-700 border-red-200">
                    {ins.unavailable_slot_count} unavailable
                  </Badge>
                </div>

                <div className="mt-3">
                  <p className="text-[11px] font-semibold uppercase tracking-wide text-slate-400 mb-1.5">
                    Assigned Courses ({ins.assigned_courses.length})
                  </p>
                  {ins.assigned_courses.length === 0 ? (
                    <p className="text-xs text-slate-400">No courses assigned yet.</p>
                  ) : (
                    <div className="flex flex-wrap gap-1.5">
                      {ins.assigned_courses.map((c) => (
                        <span
                          key={c.id}
                          className="text-xs px-2 py-0.5 rounded bg-slate-100 text-slate-700 font-medium"
                        >
                          {c.course_code}
                        </span>
                      ))}
                    </div>
                  )}
                </div>
              </div>

              <button
                onClick={() => openAvailability(ins)}
                className="btn-secondary w-full text-xs py-2"
              >
                <CalendarClock className="w-4 h-4" /> Configure Availability Grid
              </button>
            </div>
          ))}
        </div>
      )}

      {/* Create/Edit Instructor Modal */}
      <Modal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title={editing ? `Edit Instructor — ${editing.name}` : 'Add Instructor'}
      >
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="label-text" htmlFor="i_code">Employee Code</label>
              <input
                id="i_code"
                required
                className="input-field"
                value={form.employee_code}
                onChange={(e) => setForm({ ...form, employee_code: e.target.value })}
                placeholder="e.g. INS-006"
              />
            </div>
            <div>
              <label className="label-text" htmlFor="i_max">Max Daily Hours</label>
              <input
                id="i_max"
                type="number"
                min={1}
                max={12}
                required
                className="input-field"
                value={form.max_daily_hours}
                onChange={(e) => setForm({ ...form, max_daily_hours: e.target.value })}
              />
            </div>
          </div>
          <div>
            <label className="label-text" htmlFor="i_name">Full Name</label>
            <input
              id="i_name"
              required
              className="input-field"
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
              placeholder="e.g. Dr. Ali Raza"
            />
          </div>
          <div>
            <label className="label-text" htmlFor="i_email">Email (optional)</label>
            <input
              id="i_email"
              type="email"
              className="input-field"
              value={form.email}
              onChange={(e) => setForm({ ...form, email: e.target.value })}
            />
          </div>
          <div>
            <label className="label-text" htmlFor="i_dept">Department</label>
            <input
              id="i_dept"
              required
              className="input-field"
              value={form.department}
              onChange={(e) => setForm({ ...form, department: e.target.value })}
            />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setModalOpen(false)} className="btn-secondary">
              Cancel
            </button>
            <button type="submit" disabled={saving} className="btn-primary">
              {saving ? 'Saving...' : editing ? 'Save Changes' : 'Add Instructor'}
            </button>
          </div>
        </form>
      </Modal>

      {/* Availability Matrix Modal */}
      <Modal
        open={Boolean(availModal)}
        onClose={() => setAvailModal(null)}
        title={`Availability & Preferences — ${availModal?.name}`}
        size="xl"
      >
        <p className="text-sm text-slate-600 mb-3">
          Click any cell to cycle: <strong className="text-slate-700">Available</strong> →{' '}
          <strong className="text-emerald-700">Preferred (soft bonus)</strong> →{' '}
          <strong className="text-red-700">Unavailable (hard constraint)</strong>.
        </p>
        <div className="overflow-x-auto border border-slate-200 rounded-xl">
          <table className="w-full text-xs text-center">
            <thead className="bg-slate-50 border-b border-slate-200">
              <tr>
                <th className="px-3 py-2.5 text-left font-semibold text-slate-600">Time</th>
                {days.map((d) => (
                  <th key={d} className="px-3 py-2.5 font-semibold text-slate-700">{d}</th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {timeLabels.map((tl) => {
                const [st, et] = tl.split('-')
                return (
                  <tr key={tl}>
                    <td className="px-3 py-2 text-left font-medium text-slate-600 whitespace-nowrap">
                      {st}–{et}
                    </td>
                    {days.map((d) => {
                      const slot = activeSlots.find(
                        (s) => s.day === d && s.start_time === st && s.end_time === et
                      )
                      if (!slot) return <td key={d} className="p-2 text-slate-300">—</td>
                      const state = availMap[slot.id] || 'available'
                      const cls =
                        state === 'preferred'
                          ? 'bg-emerald-100 text-emerald-800 border-emerald-300'
                          : state === 'unavailable'
                            ? 'bg-red-100 text-red-800 border-red-300'
                            : 'bg-white text-slate-600 border-slate-200 hover:bg-slate-50'
                      return (
                        <td key={d} className="p-1.5">
                          <button
                            type="button"
                            onClick={() => cycleState(slot.id)}
                            className={`w-full py-2 px-2 rounded-lg border font-semibold capitalize transition-colors ${cls}`}
                          >
                            {state}
                          </button>
                        </td>
                      )
                    })}
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
        <div className="flex justify-end gap-2 mt-5">
          <button type="button" onClick={() => setAvailModal(null)} className="btn-secondary">
            Cancel
          </button>
          <button type="button" disabled={saving} onClick={saveAvailability} className="btn-primary">
            {saving ? 'Saving...' : 'Save Availability'}
          </button>
        </div>
      </Modal>

      <ConfirmDialog
        open={Boolean(confirmDelete)}
        title="Remove Instructor"
        message={`Remove "${confirmDelete?.name}"? Instructors referenced by courses or timetables cannot be removed.`}
        confirmLabel="Remove"
        onConfirm={handleDelete}
        onCancel={() => setConfirmDelete(null)}
      />
    </div>
  )
}
