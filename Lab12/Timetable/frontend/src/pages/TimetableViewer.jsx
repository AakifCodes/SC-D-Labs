import React, { useEffect, useMemo, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  CalendarDays,
  CheckCircle2,
  AlertOctagon,
  ShieldCheck,
  Wand2,
  FlaskConical,
  Pencil,
  Filter,
} from 'lucide-react'
import {
  timetableApi,
  timeSlotApi,
  classroomApi,
  instructorApi,
  extractErrorMessage,
} from '../services/api'
import {
  PageHeader,
  Badge,
  LoadingSpinner,
  EmptyState,
  Modal,
} from '../components/UI'
import {
  WEEKDAY_ORDER,
  courseColorClass,
  statusBadgeClass,
  toMinutes,
  conflictTypeLabel,
} from '../utils/formatters'
import { useToast } from '../context/ToastContext'
import { useAuth } from '../context/AuthContext'

export default function TimetableViewer() {
  const [timetable, setTimetable] = useState(null)
  const [versions, setVersions] = useState([])
  const [slots, setSlots] = useState([])
  const [rooms, setRooms] = useState([])
  const [instructors, setInstructors] = useState([])
  const [viewMode, setViewMode] = useState('all') // all | section | instructor | classroom
  const [filterValue, setFilterValue] = useState('')
  const [loading, setLoading] = useState(true)
  const [editEntry, setEditEntry] = useState(null)
  const [editForm, setEditForm] = useState({})
  const [editConflicts, setEditConflicts] = useState([])
  const [saving, setSaving] = useState(false)
  const toast = useToast()
  const { isAdmin } = useAuth()

  const loadData = async (versionId = null) => {
    try {
      const [vers, sl, rm, ins, active] = await Promise.all([
        timetableApi.versions(),
        timeSlotApi.list(),
        isAdmin ? classroomApi.list() : Promise.resolve([]),
        isAdmin ? instructorApi.list() : Promise.resolve([]),
        versionId ? timetableApi.getVersion(versionId) : timetableApi.active(),
      ])
      setVersions(vers)
      setSlots(sl)
      setRooms(rm)
      setInstructors(ins)
      setTimetable(active?.id ? active : null)
    } catch (err) {
      toast.error(extractErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadData()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const sectionOptions = useMemo(() => {
    if (!timetable?.entries) return []
    return [...new Set(timetable.entries.map((e) => e.section_code))].sort()
  }, [timetable])

  const instructorOptions = useMemo(() => {
    if (!timetable?.entries) return []
    return [...new Set(timetable.entries.map((e) => e.instructor_name))].sort()
  }, [timetable])

  const roomOptions = useMemo(() => {
    if (!timetable?.entries) return []
    return [...new Set(timetable.entries.map((e) => e.room_number))].sort()
  }, [timetable])

  const filteredEntries = useMemo(() => {
    if (!timetable?.entries) return []
    if (viewMode === 'all' || !filterValue) return timetable.entries
    if (viewMode === 'section') return timetable.entries.filter((e) => e.section_code === filterValue)
    if (viewMode === 'instructor') return timetable.entries.filter((e) => e.instructor_name === filterValue)
    if (viewMode === 'classroom') return timetable.entries.filter((e) => e.room_number === filterValue)
    return timetable.entries
  }, [timetable, viewMode, filterValue])

  const days = useMemo(() => {
    const set = new Set(slots.map((s) => s.day))
    ;(timetable?.entries || []).forEach((e) => set.add(e.day))
    return [...set].sort((a, b) => (WEEKDAY_ORDER[a] ?? 99) - (WEEKDAY_ORDER[b] ?? 99))
  }, [slots, timetable])

  const timeRows = useMemo(() => {
    const map = new Map()
    slots.forEach((s) => {
      const key = `${s.start_time}-${s.end_time}`
      if (!map.has(key)) {
        map.set(key, {
          key,
          start_time: s.start_time,
          end_time: s.end_time,
          is_break: s.is_break,
          label: s.label,
        })
      }
    })
    return [...map.values()].sort((a, b) => toMinutes(a.start_time) - toMinutes(b.start_time))
  }, [slots])

  const openEditModal = (entry) => {
    setEditEntry(entry)
    setEditConflicts([])
    setEditForm({
      day: entry.day,
      start_time: entry.start_time,
      end_time: entry.end_time,
      classroom_id: entry.classroom_id,
      instructor_id: entry.instructor_id,
      notes: entry.notes || '',
    })
  }

  const submitEdit = async (e) => {
    e.preventDefault()
    if (!timetable || !editEntry) return
    setSaving(true)
    setEditConflicts([])
    try {
      const updated = await timetableApi.editEntry(timetable.id, editEntry.id, {
        ...editForm,
        classroom_id: Number(editForm.classroom_id),
        instructor_id: Number(editForm.instructor_id),
      })
      setTimetable(updated)
      setEditEntry(null)
      toast.success(`Updated ${editEntry.course_code} and verified 0 conflicts.`)
    } catch (err) {
      const conflicts = err.response?.data?.details?.conflicts || []
      setEditConflicts(conflicts)
      toast.error(extractErrorMessage(err))
    } finally {
      setSaving(false)
    }
  }

  const handleApprove = async () => {
    if (!timetable) return
    try {
      const updated = await timetableApi.approve(timetable.id)
      setTimetable(updated)
      toast.success(`Approved timetable "${updated.name}".`)
    } catch (err) {
      toast.error(extractErrorMessage(err))
    }
  }

  if (loading) return <LoadingSpinner label="Loading timetable viewer..." />

  if (!timetable) {
    return (
      <div>
        <PageHeader
          title="Timetable Viewer"
          description={isAdmin ? 'View, filter, edit, validate, and approve weekly schedules.' : 'View and filter published weekly schedules.'}
        />
        <EmptyState
          icon={CalendarDays}
          title="No timetables generated yet"
          description={isAdmin
            ? 'Generate an optimized weekly timetable using OR-Tools CP-SAT first.'
            : 'Ask your administrator to publish the first timetable.'}
          action={isAdmin ? (
            <Link to="/generate" className="btn-primary">
              <Wand2 className="w-4 h-4" /> Generate Timetable
            </Link>
          ) : null}
        />
      </div>
    )
  }

  const isValid = timetable.validation?.is_valid ?? timetable.conflict_count === 0

  return (
    <div>
      <PageHeader
        title="Timetable Viewer"
        description={isAdmin
          ? `${timetable.name} • Click any class card to edit it with real-time constraint validation.`
          : `${timetable.name} • Click a filter to view the published schedule.`}
        actions={
          <>
            <select
              className="input-field w-auto text-sm py-2"
              value={timetable.id}
              aria-label="Select timetable version"
              onChange={(e) => loadData(Number(e.target.value))}
            >
              {versions.map((v) => (
                <option key={v.id} value={v.id}>
                  #{v.id} — {v.name} ({v.status})
                </option>
              ))}
            </select>
            {isAdmin && !timetable.is_approved && (
              <button
                onClick={handleApprove}
                disabled={!isValid}
                className="btn-primary"
                title={isValid ? 'Approve this valid timetable' : 'Resolve conflicts before approving'}
              >
                <ShieldCheck className="w-4 h-4" /> Approve
              </button>
            )}
          </>
        }
      />

      {/* Validation Status & Filters */}
      <div className="card p-4 mb-5 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div className="flex flex-wrap items-center gap-2.5">
          <Badge className={statusBadgeClass(timetable.status)}>
            {timetable.status.toUpperCase()}
          </Badge>
          {isValid ? (
            <span className="inline-flex items-center gap-1.5 text-sm font-medium text-emerald-700">
              <CheckCircle2 className="w-4 h-4" /> Valid — 0 Hard Conflicts
            </span>
          ) : (
            <Link
              to="/conflicts"
              className="inline-flex items-center gap-1.5 text-sm font-semibold text-red-700 hover:underline"
            >
              <AlertOctagon className="w-4 h-4" /> {timetable.conflict_count} Conflict(s) Detected
            </Link>
          )}
          <span className="text-xs text-slate-500">
            Quality: <strong>{timetable.quality_score}/100</strong>
          </span>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <Filter className="w-4 h-4 text-slate-400" />
          {[
            ['all', 'All Classes'],
            ['section', 'By Section'],
            ['instructor', 'By Instructor'],
            ['classroom', 'By Classroom'],
          ].map(([mode, label]) => (
            <button
              key={mode}
              type="button"
              onClick={() => {
                setViewMode(mode)
                if (mode === 'section') setFilterValue(sectionOptions[0] || '')
                else if (mode === 'instructor') setFilterValue(instructorOptions[0] || '')
                else if (mode === 'classroom') setFilterValue(roomOptions[0] || '')
                else setFilterValue('')
              }}
              className={`px-3 py-1.5 rounded-lg text-xs font-semibold border transition-colors ${
                viewMode === mode
                  ? 'bg-brand-600 text-white border-brand-600'
                  : 'bg-white text-slate-600 border-slate-200 hover:bg-slate-50'
              }`}
            >
              {label}
            </button>
          ))}

          {viewMode !== 'all' && (
            <select
              className="input-field w-auto py-1.5 text-xs"
              value={filterValue}
              onChange={(e) => setFilterValue(e.target.value)}
              aria-label="Filter value"
            >
              {(viewMode === 'section'
                ? sectionOptions
                : viewMode === 'instructor'
                  ? instructorOptions
                  : roomOptions
              ).map((opt) => (
                <option key={opt} value={opt}>{opt}</option>
              ))}
            </select>
          )}
        </div>
      </div>

      {/* Weekly Calendar Grid */}
      <div className="card overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full border-collapse min-w-[900px]">
            <thead>
              <tr className="bg-slate-900 text-white text-xs uppercase tracking-wider">
                <th className="p-3 text-left w-32 border-r border-slate-700">Time</th>
                {days.map((day) => (
                  <th key={day} className="p-3 text-center border-r border-slate-700 last:border-r-0">
                    {day}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {timeRows.map((row) => {
                if (row.is_break) {
                  return (
                    <tr key={row.key} className="bg-amber-50 border-t border-b border-amber-200">
                      <td className="px-3 py-2 text-xs font-semibold text-amber-800 whitespace-nowrap">
                        {row.start_time}–{row.end_time}
                      </td>
                      <td
                        colSpan={days.length}
                        className="px-3 py-2 text-center text-xs font-semibold text-amber-800 tracking-wide uppercase"
                      >
                        {row.label || 'Break Period'}
                      </td>
                    </tr>
                  )
                }

                const rStart = toMinutes(row.start_time)
                const rEnd = toMinutes(row.end_time)

                return (
                  <tr key={row.key} className="border-t border-slate-200 align-top">
                    <td className="px-3 py-3 text-xs font-semibold text-slate-600 bg-slate-50 border-r border-slate-200 whitespace-nowrap">
                      <div>{row.start_time}</div>
                      <div className="text-slate-400">{row.end_time}</div>
                    </td>
                    {days.map((day) => {
                      const cellEntries = filteredEntries.filter(
                        (e) =>
                          e.day === day &&
                          toMinutes(e.start_time) < rEnd &&
                          rStart < toMinutes(e.end_time)
                      )
                      return (
                        <td
                          key={day}
                          className="p-2 border-r border-slate-200 last:border-r-0 align-top min-w-[155px]"
                        >
                          <div className="space-y-1.5">
                            {cellEntries.map((entry) => {
                              const isStart = toMinutes(entry.start_time) === rStart
                              const EntryCard = isAdmin ? 'button' : 'div'
                              return (
                                <EntryCard
                                  key={`${entry.id}-${row.key}`}
                                  type={isAdmin ? 'button' : undefined}
                                  onClick={isAdmin ? () => openEditModal(entry) : undefined}
                                  className={`w-full text-left p-2 rounded-lg border transition-shadow hover:shadow-md ${courseColorClass(
                                    entry.course_code,
                                    entry.is_lab
                                  )}`}
                                >
                                  <div className="flex items-center justify-between gap-1">
                                    <span className="text-xs font-bold truncate flex items-center gap-1">
                                      {entry.is_lab && <FlaskConical className="w-3 h-3 shrink-0" />}
                                      {entry.course_code}
                                      {!isStart && <span className="text-[10px] font-normal">(cont.)</span>}
                                    </span>
                                    {isAdmin && <Pencil className="w-3 h-3 opacity-50 shrink-0" />}
                                  </div>
                                  <p className="text-[11px] font-medium truncate mt-0.5 opacity-90">
                                    {entry.course_title}
                                  </p>
                                  <div className="mt-1 flex flex-wrap gap-x-2 text-[10px] opacity-80">
                                    <span>{entry.instructor_name}</span>
                                    <span>• {entry.room_number}</span>
                                    <span>• {entry.section_code}</span>
                                  </div>
                                  <p className="text-[10px] opacity-70 mt-0.5">
                                    {entry.start_time}–{entry.end_time}
                                    {entry.is_manual_override ? ' • Edited' : ''}
                                  </p>
                                </EntryCard>
                              )
                            })}
                          </div>
                        </td>
                      )
                    })}
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>
      </div>

      {/* Manual Edit Modal (FR07) */}
      <Modal
        open={Boolean(editEntry)}
        onClose={() => setEditEntry(null)}
        title={`Edit Entry — ${editEntry?.course_code} (${editEntry?.course_title})`}
        size="lg"
      >
        {editEntry && (
          <form onSubmit={submitEdit} className="space-y-4">
            <p className="text-xs text-slate-500">
              Section <strong>{editEntry.section_code}</strong> ({editEntry.student_count} students) •{' '}
              {editEntry.is_lab ? 'Laboratory Course (requires Laboratory room)' : 'Lecture Course'}.
              Every edit is checked against all six hard constraints before saving.
            </p>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div>
                <label className="label-text" htmlFor="ed_day">Day</label>
                <select
                  id="ed_day"
                  className="input-field"
                  value={editForm.day}
                  onChange={(e) => setEditForm({ ...editForm, day: e.target.value })}
                >
                  {days.map((d) => (
                    <option key={d} value={d}>{d}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="label-text" htmlFor="ed_st">Start Time</label>
                <input
                  id="ed_st"
                  type="time"
                  required
                  className="input-field"
                  value={editForm.start_time}
                  onChange={(e) => setEditForm({ ...editForm, start_time: e.target.value })}
                />
              </div>
              <div>
                <label className="label-text" htmlFor="ed_et">End Time</label>
                <input
                  id="ed_et"
                  type="time"
                  required
                  className="input-field"
                  value={editForm.end_time}
                  onChange={(e) => setEditForm({ ...editForm, end_time: e.target.value })}
                />
              </div>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div>
                <label className="label-text" htmlFor="ed_room">Classroom</label>
                <select
                  id="ed_room"
                  className="input-field"
                  value={editForm.classroom_id}
                  onChange={(e) => setEditForm({ ...editForm, classroom_id: e.target.value })}
                >
                  {rooms.map((r) => (
                    <option key={r.id} value={r.id}>
                      {r.room_number} ({r.room_type}, cap {r.capacity})
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="label-text" htmlFor="ed_ins">Instructor</label>
                <select
                  id="ed_ins"
                  className="input-field"
                  value={editForm.instructor_id}
                  onChange={(e) => setEditForm({ ...editForm, instructor_id: e.target.value })}
                >
                  {instructors.map((i) => (
                    <option key={i.id} value={i.id}>{i.name}</option>
                  ))}
                </select>
              </div>
            </div>

            <div>
              <label className="label-text" htmlFor="ed_notes">Notes (optional)</label>
              <input
                id="ed_notes"
                className="input-field"
                value={editForm.notes}
                onChange={(e) => setEditForm({ ...editForm, notes: e.target.value })}
                placeholder="Reason for manual change"
              />
            </div>

            {editConflicts.length > 0 && (
              <div className="rounded-xl border border-red-200 bg-red-50 p-4 space-y-2">
                <p className="text-sm font-semibold text-red-900 flex items-center gap-1.5">
                  <AlertOctagon className="w-4 h-4" /> Edit Rejected — Conflicts Detected
                </p>
                {editConflicts.map((c, idx) => (
                  <div key={idx} className="text-xs text-red-800 bg-white/70 rounded-lg p-2.5 border border-red-100">
                    <span className="font-bold">{conflictTypeLabel(c.conflict_type)}: </span>
                    {c.message}
                    {c.suggestion && (
                      <p className="mt-1 text-red-600">Hint: {c.suggestion}</p>
                    )}
                  </div>
                ))}
              </div>
            )}

            <div className="flex justify-end gap-2 pt-2">
              <button type="button" onClick={() => setEditEntry(null)} className="btn-secondary">
                Cancel
              </button>
              <button type="submit" disabled={saving} className="btn-primary">
                {saving ? 'Validating...' : 'Validate & Save Edit'}
              </button>
            </div>
          </form>
        )}
      </Modal>
    </div>
  )
}
