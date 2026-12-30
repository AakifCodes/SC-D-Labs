import React, { useEffect, useState } from 'react'
import { Plus, Pencil, Trash2, Building2, FlaskConical } from 'lucide-react'
import { classroomApi, extractErrorMessage } from '../services/api'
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
  room_number: '',
  building: 'Academic Block A',
  capacity: 50,
  room_type: 'Lecture Room',
  is_available: true,
}

export default function Classrooms() {
  const [rooms, setRooms] = useState([])
  const [loading, setLoading] = useState(true)
  const [modalOpen, setModalOpen] = useState(false)
  const [editing, setEditing] = useState(null)
  const [form, setForm] = useState(EMPTY_FORM)
  const [saving, setSaving] = useState(false)
  const [confirmDelete, setConfirmDelete] = useState(null)
  const toast = useToast()

  const loadRooms = async () => {
    try {
      setRooms(await classroomApi.list())
    } catch (err) {
      toast.error(extractErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadRooms()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const openCreate = () => {
    setEditing(null)
    setForm(EMPTY_FORM)
    setModalOpen(true)
  }

  const openEdit = (room) => {
    setEditing(room)
    setForm({
      room_number: room.room_number,
      building: room.building,
      capacity: room.capacity,
      room_type: room.room_type,
      is_available: room.is_available,
    })
    setModalOpen(true)
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    setSaving(true)
    try {
      const payload = { ...form, capacity: Number(form.capacity) }
      if (editing) {
        await classroomApi.update(editing.id, payload)
        toast.success(`Updated classroom ${payload.room_number}.`)
      } else {
        await classroomApi.create(payload)
        toast.success(`Added classroom ${payload.room_number}.`)
      }
      setModalOpen(false)
      await loadRooms()
    } catch (err) {
      toast.error(extractErrorMessage(err))
    } finally {
      setSaving(false)
    }
  }

  const handleDelete = async () => {
    if (!confirmDelete) return
    try {
      await classroomApi.remove(confirmDelete.id)
      toast.success(`Removed classroom ${confirmDelete.room_number}.`)
      setConfirmDelete(null)
      await loadRooms()
    } catch (err) {
      toast.error(extractErrorMessage(err))
      setConfirmDelete(null)
    }
  }

  if (loading) return <LoadingSpinner label="Loading classrooms..." />

  return (
    <div>
      <PageHeader
        title="Classrooms"
        description="Manage lecture rooms and specialized laboratories, capacities (Constraint 5), and room availability."
        actions={
          <button onClick={openCreate} className="btn-primary">
            <Plus className="w-4 h-4" /> Add Classroom
          </button>
        }
      />

      {rooms.length === 0 ? (
        <EmptyState
          icon={Building2}
          title="No classrooms found"
          description="Add lecture rooms and laboratories before generating a timetable."
        />
      ) : (
        <div className="card overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="bg-slate-50 border-b border-slate-200 text-xs uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="px-4 py-3">Room Number</th>
                  <th className="px-4 py-3">Building</th>
                  <th className="px-4 py-3">Type</th>
                  <th className="px-4 py-3">Capacity</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {rooms.map((r) => (
                  <tr key={r.id} className="hover:bg-slate-50/70">
                    <td className="px-4 py-3 font-semibold text-slate-900">{r.room_number}</td>
                    <td className="px-4 py-3 text-slate-600">{r.building}</td>
                    <td className="px-4 py-3">
                      {r.room_type === 'Laboratory' ? (
                        <Badge className="bg-violet-50 text-violet-800 border-violet-200 gap-1">
                          <FlaskConical className="w-3 h-3" /> Laboratory
                        </Badge>
                      ) : (
                        <Badge className="bg-brand-50 text-brand-700 border-brand-200">
                          Lecture Room
                        </Badge>
                      )}
                    </td>
                    <td className="px-4 py-3 font-medium text-slate-800">{r.capacity} seats</td>
                    <td className="px-4 py-3">
                      <Badge
                        className={
                          r.is_available
                            ? 'bg-emerald-50 text-emerald-700 border-emerald-200'
                            : 'bg-red-50 text-red-700 border-red-200'
                        }
                      >
                        {r.is_available ? 'Available' : 'Unavailable'}
                      </Badge>
                    </td>
                    <td className="px-4 py-3 text-right">
                      <div className="inline-flex items-center gap-1">
                        <button
                          onClick={() => openEdit(r)}
                          className="p-1.5 rounded-lg text-slate-500 hover:bg-slate-100 hover:text-brand-600"
                          aria-label={`Edit ${r.room_number}`}
                        >
                          <Pencil className="w-4 h-4" />
                        </button>
                        <button
                          onClick={() => setConfirmDelete(r)}
                          className="p-1.5 rounded-lg text-slate-500 hover:bg-red-50 hover:text-red-600"
                          aria-label={`Delete ${r.room_number}`}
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
        title={editing ? `Edit Classroom — ${editing.room_number}` : 'Add Classroom'}
      >
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="label-text" htmlFor="r_num">Room Number</label>
              <input
                id="r_num"
                required
                className="input-field"
                value={form.room_number}
                onChange={(e) => setForm({ ...form, room_number: e.target.value })}
                placeholder="e.g. R-305 or LAB-3"
              />
            </div>
            <div>
              <label className="label-text" htmlFor="r_cap">Capacity</label>
              <input
                id="r_cap"
                type="number"
                min={1}
                max={1000}
                required
                className="input-field"
                value={form.capacity}
                onChange={(e) => setForm({ ...form, capacity: e.target.value })}
              />
            </div>
          </div>
          <div>
            <label className="label-text" htmlFor="r_bld">Building</label>
            <input
              id="r_bld"
              required
              className="input-field"
              value={form.building}
              onChange={(e) => setForm({ ...form, building: e.target.value })}
            />
          </div>
          <div>
            <label className="label-text" htmlFor="r_type">Room Type</label>
            <select
              id="r_type"
              className="input-field"
              value={form.room_type}
              onChange={(e) => setForm({ ...form, room_type: e.target.value })}
            >
              <option value="Lecture Room">Lecture Room</option>
              <option value="Laboratory">Laboratory</option>
            </select>
          </div>
          <label className="flex items-center gap-2.5 cursor-pointer">
            <input
              type="checkbox"
              checked={form.is_available}
              onChange={(e) => setForm({ ...form, is_available: e.target.checked })}
              className="rounded border-slate-300 text-brand-600"
            />
            <span className="text-sm text-slate-700">Available for scheduling</span>
          </label>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setModalOpen(false)} className="btn-secondary">
              Cancel
            </button>
            <button type="submit" disabled={saving} className="btn-primary">
              {saving ? 'Saving...' : editing ? 'Save Changes' : 'Add Classroom'}
            </button>
          </div>
        </form>
      </Modal>

      <ConfirmDialog
        open={Boolean(confirmDelete)}
        title="Remove Classroom"
        message={`Remove classroom "${confirmDelete?.room_number}"?`}
        confirmLabel="Remove"
        onConfirm={handleDelete}
        onCancel={() => setConfirmDelete(null)}
      />
    </div>
  )
}
