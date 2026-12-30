import React, { useEffect, useState } from 'react'
import { Plus, Search, Pencil, Trash2, BookOpen, FlaskConical } from 'lucide-react'
import {
  courseApi,
  instructorApi,
  sectionApi,
  extractErrorMessage,
} from '../services/api'
import {
  PageHeader,
  Modal,
  ConfirmDialog,
  LoadingSpinner,
  EmptyState,
  Badge,
} from '../components/UI'
import { useToast } from '../context/ToastContext'

const EMPTY_FORM = {
  course_code: '',
  title: '',
  credit_hours: 3,
  weekly_sessions: 2,
  session_duration_minutes: 60,
  is_lab: false,
  required_room_type: 'Lecture Room',
  instructor_id: '',
  section_id: '',
}

export default function Courses() {
  const [courses, setCourses] = useState([])
  const [instructors, setInstructors] = useState([])
  const [sections, setSections] = useState([])
  const [search, setSearch] = useState('')
  const [loading, setLoading] = useState(true)
  const [modalOpen, setModalOpen] = useState(false)
  const [editing, setEditing] = useState(null)
  const [form, setForm] = useState(EMPTY_FORM)
  const [saving, setSaving] = useState(false)
  const [confirmDelete, setConfirmDelete] = useState(null)
  const toast = useToast()

  const loadAll = async (q = search) => {
    try {
      const [c, i, s] = await Promise.all([
        courseApi.list(q),
        instructorApi.list(),
        sectionApi.list(),
      ])
      setCourses(c)
      setInstructors(i)
      setSections(s)
    } catch (err) {
      toast.error(extractErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadAll('')
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const openCreate = () => {
    setEditing(null)
    setForm({
      ...EMPTY_FORM,
      instructor_id: instructors[0]?.id || '',
      section_id: sections[0]?.id || '',
    })
    setModalOpen(true)
  }

  const openEdit = (course) => {
    setEditing(course)
    setForm({
      course_code: course.course_code,
      title: course.title,
      credit_hours: course.credit_hours,
      weekly_sessions: course.weekly_sessions,
      session_duration_minutes: course.session_duration_minutes,
      is_lab: course.is_lab,
      required_room_type: course.required_room_type,
      instructor_id: course.instructor_id,
      section_id: course.section_id,
    })
    setModalOpen(true)
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setSaving(true)
    try {
      const payload = {
        ...form,
        credit_hours: Number(form.credit_hours),
        weekly_sessions: Number(form.weekly_sessions),
        session_duration_minutes: Number(form.session_duration_minutes),
        instructor_id: Number(form.instructor_id),
        section_id: Number(form.section_id),
        required_room_type: form.is_lab ? 'Laboratory' : form.required_room_type,
      }
      if (editing) {
        await courseApi.update(editing.id, payload)
        toast.success(`Updated course ${payload.course_code}.`)
      } else {
        await courseApi.create(payload)
        toast.success(`Added course ${payload.course_code}.`)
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
      await courseApi.remove(confirmDelete.id)
      toast.success(`Deleted course ${confirmDelete.course_code}.`)
      setConfirmDelete(null)
      await loadAll()
    } catch (err) {
      toast.error(extractErrorMessage(err))
      setConfirmDelete(null)
    }
  }

  const handleSearch = (e) => {
    const val = e.target.value
    setSearch(val)
    courseApi.list(val).then(setCourses).catch((err) => toast.error(extractErrorMessage(err)))
  }

  if (loading) return <LoadingSpinner label="Loading courses..." />

  return (
    <div>
      <PageHeader
        title="Courses"
        description="Manage lecture and laboratory courses, weekly sessions, durations, assigned instructors, and sections."
        actions={
          <button onClick={openCreate} className="btn-primary">
            <Plus className="w-4 h-4" /> Add Course
          </button>
        }
      />

      <div className="card p-4 mb-5 flex flex-col sm:flex-row sm:items-center gap-3">
        <div className="relative flex-1">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={search}
            onChange={handleSearch}
            placeholder="Search courses by code or title..."
            className="input-field pl-9"
            aria-label="Search courses"
          />
        </div>
        <span className="text-xs font-medium text-slate-500">
          Showing {courses.length} course(s)
        </span>
      </div>

      {courses.length === 0 ? (
        <EmptyState
          icon={BookOpen}
          title="No courses found"
          description="Add your first university course or reset the sample dataset from Settings."
          action={
            <button onClick={openCreate} className="btn-primary">
              <Plus className="w-4 h-4" /> Add Course
            </button>
          }
        />
      ) : (
        <div className="card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 border-b border-slate-200 text-xs uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="px-4 py-3">Code</th>
                  <th className="px-4 py-3">Title</th>
                  <th className="px-4 py-3">Instructor</th>
                  <th className="px-4 py-3">Section</th>
                  <th className="px-4 py-3">Sessions / Duration</th>
                  <th className="px-4 py-3">Room Type</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {courses.map((c) => (
                  <tr key={c.id} className="hover:bg-slate-50/70">
                    <td className="px-4 py-3 font-semibold text-slate-900">{c.course_code}</td>
                    <td className="px-4 py-3 text-slate-700">{c.title}</td>
                    <td className="px-4 py-3 text-slate-600">{c.instructor_name}</td>
                    <td className="px-4 py-3">
                      <Badge className="bg-slate-100 text-slate-700 border-slate-200">
                        {c.section_code}
                      </Badge>
                    </td>
                    <td className="px-4 py-3 text-slate-600">
                      {c.weekly_sessions}× / wk • {c.session_duration_minutes} min
                    </td>
                    <td className="px-4 py-3">
                      {c.is_lab ? (
                        <Badge className="bg-violet-50 text-violet-800 border-violet-200 gap-1">
                          <FlaskConical className="w-3 h-3" /> Laboratory
                        </Badge>
                      ) : (
                        <Badge className="bg-brand-50 text-brand-700 border-brand-200">
                          Lecture Room
                        </Badge>
                      )}
                    </td>
                    <td className="px-4 py-3 text-right">
                      <div className="inline-flex items-center gap-1">
                        <button
                          onClick={() => openEdit(c)}
                          className="p-1.5 rounded-lg text-slate-500 hover:bg-slate-100 hover:text-brand-600"
                          aria-label={`Edit ${c.course_code}`}
                        >
                          <Pencil className="w-4 h-4" />
                        </button>
                        <button
                          onClick={() => setConfirmDelete(c)}
                          className="p-1.5 rounded-lg text-slate-500 hover:bg-red-50 hover:text-red-600"
                          aria-label={`Delete ${c.course_code}`}
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      <Modal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title={editing ? `Edit Course — ${editing.course_code}` : 'Add Course'}
        size="lg"
      >
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="label-text" htmlFor="c_code">Course Code</label>
              <input
                id="c_code"
                required
                className="input-field"
                value={form.course_code}
                onChange={(e) => setForm({ ...form, course_code: e.target.value })}
                placeholder="e.g. SE301"
              />
            </div>
            <div>
              <label className="label-text" htmlFor="c_credits">Credit Hours</label>
              <input
                id="c_credits"
                type="number"
                min={1}
                max={8}
                required
                className="input-field"
                value={form.credit_hours}
                onChange={(e) => setForm({ ...form, credit_hours: e.target.value })}
              />
            </div>
          </div>

          <div>
            <label className="label-text" htmlFor="c_title">Course Title</label>
            <input
              id="c_title"
              required
              className="input-field"
              value={form.title}
              onChange={(e) => setForm({ ...form, title: e.target.value })}
              placeholder="e.g. Software Design & Architecture"
            />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="label-text" htmlFor="c_ins">Assigned Instructor</label>
              <select
                id="c_ins"
                required
                className="input-field"
                value={form.instructor_id}
                onChange={(e) => setForm({ ...form, instructor_id: e.target.value })}
              >
                <option value="">Select instructor...</option>
                {instructors.map((i) => (
                  <option key={i.id} value={i.id}>{i.name}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="label-text" htmlFor="c_sec">Student Section</label>
              <select
                id="c_sec"
                required
                className="input-field"
                value={form.section_id}
                onChange={(e) => setForm({ ...form, section_id: e.target.value })}
              >
                <option value="">Select section...</option>
                {sections.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.code} ({s.student_count} students)
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="label-text" htmlFor="c_ws">Weekly Sessions</label>
              <input
                id="c_ws"
                type="number"
                min={1}
                max={10}
                required
                className="input-field"
                value={form.weekly_sessions}
                onChange={(e) => setForm({ ...form, weekly_sessions: e.target.value })}
              />
            </div>
            <div>
              <label className="label-text" htmlFor="c_dur">Session Duration (minutes)</label>
              <select
                id="c_dur"
                className="input-field"
                value={form.session_duration_minutes}
                onChange={(e) => setForm({ ...form, session_duration_minutes: Number(e.target.value) })}
              >
                <option value={60}>60 min (1 slot)</option>
                <option value={90}>90 min</option>
                <option value={120}>120 min (2 contiguous slots)</option>
                <option value={180}>180 min (3 contiguous slots)</option>
              </select>
            </div>
          </div>

          <label className="flex items-center gap-2.5 p-3 rounded-lg border border-slate-200 bg-slate-50 cursor-pointer">
            <input
              type="checkbox"
              checked={form.is_lab}
              onChange={(e) =>
                setForm({
                  ...form,
                  is_lab: e.target.checked,
                  required_room_type: e.target.checked ? 'Laboratory' : 'Lecture Room',
                  session_duration_minutes: e.target.checked ? 120 : form.session_duration_minutes,
                })
              }
              className="rounded border-slate-300 text-brand-600 focus:ring-brand-500"
            />
            <span className="text-sm font-medium text-slate-800">
              Laboratory Course (enforces Constraint 6: requires a Laboratory room)
            </span>
          </label>

          <div className="flex justify-end gap-2.5 pt-2">
            <button type="button" onClick={() => setModalOpen(false)} className="btn-secondary">
              Cancel
            </button>
            <button type="submit" disabled={saving} className="btn-primary">
              {saving ? 'Saving...' : editing ? 'Save Changes' : 'Add Course'}
            </button>
          </div>
        </form>
      </Modal>

      <ConfirmDialog
        open={Boolean(confirmDelete)}
        title="Delete Course"
        message={`Delete course "${confirmDelete?.course_code} — ${confirmDelete?.title}"? This action cannot be undone.`}
        confirmLabel="Delete"
        onConfirm={handleDelete}
        onCancel={() => setConfirmDelete(null)}
      />
    </div>
  )
}
