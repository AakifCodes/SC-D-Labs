import React, { useEffect, useState } from 'react'
import { Plus, Pencil, Trash2, GraduationCap } from 'lucide-react'
import { sectionApi, extractErrorMessage } from '../services/api'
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
  code: '',
  name: '',
  department: 'Software Engineering',
  semester: 1,
  student_count: 40,
}

export default function Sections() {
  const [sections, setSections] = useState([])
  const [loading, setLoading] = useState(true)
  const [modalOpen, setModalOpen] = useState(false)
  const [editing, setEditing] = useState(null)
  const [form, setForm] = useState(EMPTY_FORM)
  const [saving, setSaving] = useState(false)
  const [confirmDelete, setConfirmDelete] = useState(null)
  const toast = useToast()

  const loadSections = async () => {
    try {
      setSections(await sectionApi.list())
    } catch (err) {
      toast.error(extractErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadSections()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const openCreate = () => {
    setEditing(null)
    setForm(EMPTY_FORM)
    setModalOpen(true)
  }

  const openEdit = (sec) => {
    setEditing(sec)
    setForm({
      code: sec.code,
      name: sec.name,
      department: sec.department,
      semester: sec.semester,
      student_count: sec.student_count,
    })
    setModalOpen(true)
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setSaving(true)
    try {
      const payload = {
        ...form,
        semester: Number(form.semester),
        student_count: Number(form.student_count),
      }
      if (editing) {
        await sectionApi.update(editing.id, payload)
        toast.success(`Updated section ${payload.code}.`)
      } else {
        await sectionApi.create(payload)
        toast.success(`Added section ${payload.code}.`)
      }
      setModalOpen(false)
      await loadSections()
    } catch (err) {
      toast.error(extractErrorMessage(err))
    } finally {
      setSaving(false)
    }
  }

  const handleDelete = async () => {
    if (!confirmDelete) return
    try {
      await sectionApi.remove(confirmDelete.id)
      toast.success(`Removed section ${confirmDelete.code}.`)
      setConfirmDelete(null)
      await loadSections()
    } catch (err) {
      toast.error(extractErrorMessage(err))
      setConfirmDelete(null)
    }
  }

  if (loading) return <LoadingSpinner label="Loading student sections..." />

  return (
    <div>
      <PageHeader
        title="Student Sections"
        description="Configure student cohorts and enrollment counts enforced against classroom seating capacities."
        actions={
          <button onClick={openCreate} className="btn-primary">
            <Plus className="w-4 h-4" /> Add Section
          </button>
        }
      />

      {sections.length === 0 ? (
        <EmptyState
          icon={GraduationCap}
          title="No student sections"
          description="Add a student section to assign courses."
        />
      ) : (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
          {sections.map((s) => (
            <div key={s.id} className="card p-5">
              <div className="flex items-start justify-between">
                <div>
                  <Badge className="bg-brand-50 text-brand-700 border-brand-200">{s.code}</Badge>
                  <h3 className="mt-2 text-base font-bold text-slate-900">{s.name}</h3>
                  <p className="text-xs text-slate-500">{s.department}</p>
                </div>
                <div className="flex gap-1">
                  <button
                    onClick={() => openEdit(s)}
                    className="p-1.5 rounded-lg text-slate-400 hover:bg-slate-100 hover:text-brand-600"
                    aria-label={`Edit ${s.code}`}
                  >
                    <Pencil className="w-4 h-4" />
                  </button>
                  <button
                    onClick={() => setConfirmDelete(s)}
                    className="p-1.5 rounded-lg text-slate-400 hover:bg-red-50 hover:text-red-600"
                    aria-label={`Delete ${s.code}`}
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>
              <div className="mt-4 pt-3 border-t border-slate-100 flex items-center justify-between text-sm">
                <span className="text-slate-500">Semester {s.semester}</span>
                <span className="font-semibold text-slate-900">{s.student_count} students</span>
              </div>
            </div>
          ))}
        </div>
      )}

      <Modal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title={editing ? `Edit Section — ${editing.code}` : 'Add Student Section'}
      >
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="label-text" htmlFor="s_code">Section Code</label>
              <input
                id="s_code"
                required
                className="input-field"
                value={form.code}
                onChange={(e) => setForm({ ...form, code: e.target.value })}
                placeholder="e.g. CS-6A"
              />
            </div>
            <div>
              <label className="label-text" htmlFor="s_sem">Semester</label>
              <input
                id="s_sem"
                type="number"
                min={1}
                max={12}
                required
                className="input-field"
                value={form.semester}
                onChange={(e) => setForm({ ...form, semester: e.target.value })}
              />
            </div>
          </div>
          <div>
            <label className="label-text" htmlFor="s_name">Section Name</label>
            <input
              id="s_name"
              required
              className="input-field"
              value={form.name}
              onChange={(e) => setForm({ ...form, name: e.target.value })}
            />
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="label-text" htmlFor="s_dept">Department</label>
              <input
                id="s_dept"
                required
                className="input-field"
                value={form.department}
                onChange={(e) => setForm({ ...form, department: e.target.value })}
              />
            </div>
            <div>
              <label className="label-text" htmlFor="s_cnt">Student Count</label>
              <input
                id="s_cnt"
                type="number"
                min={1}
                max={500}
                required
                className="input-field"
                value={form.student_count}
                onChange={(e) => setForm({ ...form, student_count: e.target.value })}
              />
            </div>
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setModalOpen(false)} className="btn-secondary">
              Cancel
            </button>
            <button type="submit" disabled={saving} className="btn-primary">
              {saving ? 'Saving...' : editing ? 'Save Changes' : 'Add Section'}
            </button>
          </div>
        </form>
      </Modal>

      <ConfirmDialog
        open={Boolean(confirmDelete)}
        title="Delete Section"
        message={`Delete student section "${confirmDelete?.code}"?`}
        confirmLabel="Delete"
        onConfirm={handleDelete}
        onCancel={() => setConfirmDelete(null)}
      />
    </div>
  )
}
