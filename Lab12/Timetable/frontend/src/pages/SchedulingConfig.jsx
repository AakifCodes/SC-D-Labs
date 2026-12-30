import React, { useEffect, useState } from 'react'
import { Plus, Trash2, RefreshCw, Coffee, Clock } from 'lucide-react'
import { timeSlotApi, extractErrorMessage } from '../services/api'
import { PageHeader, Modal, LoadingSpinner, Badge } from '../components/UI'
import { WEEKDAY_ORDER } from '../utils/formatters'
import { useToast } from '../context/ToastContext'

const ALL_DAYS = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']

export default function SchedulingConfig() {
  const [slots, setSlots] = useState([])
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [addModal, setAddModal] = useState(false)
  const [bulk, setBulk] = useState({
    working_days: ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday'],
    start_time: '08:30',
    slot_duration_minutes: 60,
    slots_per_day: 6,
    include_break: true,
    break_after_slot: 4,
    break_duration_minutes: 60,
    break_label: 'Lunch Break',
  })
  const [single, setSingle] = useState({
    day: 'Monday',
    start_time: '15:30',
    end_time: '16:30',
    label: 'Extra Slot',
    is_break: false,
    slot_order: 10,
  })
  const toast = useToast()

  const loadSlots = async () => {
    try {
      setSlots(await timeSlotApi.list())
    } catch (err) {
      toast.error(extractErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadSlots()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const toggleDay = (day) => {
    setBulk((prev) => {
      const has = prev.working_days.includes(day)
      if (has && prev.working_days.length === 1) return prev
      return {
        ...prev,
        working_days: has
          ? prev.working_days.filter((d) => d !== day)
          : [...prev.working_days, day].sort((a, b) => WEEKDAY_ORDER[a] - WEEKDAY_ORDER[b]),
      }
    })
  }

  const handleBulkConfigure = async (e) => {
    e.preventDefault()
    setSaving(true)
    try {
      const res = await timeSlotApi.configure({
        ...bulk,
        slot_duration_minutes: Number(bulk.slot_duration_minutes),
        slots_per_day: Number(bulk.slots_per_day),
        break_after_slot: Number(bulk.break_after_slot),
        break_duration_minutes: Number(bulk.break_duration_minutes),
      })
      setSlots(res)
      toast.success(`Configured ${res.length} time slots across ${bulk.working_days.length} day(s).`)
    } catch (err) {
      toast.error(extractErrorMessage(err))
    } finally {
      setSaving(false)
    }
  }

  const handleAddSingle = async (e) => {
    e.preventDefault()
    setSaving(true)
    try {
      await timeSlotApi.create({ ...single, slot_order: Number(single.slot_order) })
      toast.success(`Added slot ${single.day} ${single.start_time}–${single.end_time}.`)
      setAddModal(false)
      await loadSlots()
    } catch (err) {
      toast.error(extractErrorMessage(err))
    } finally {
      setSaving(false)
    }
  }

  const handleDeleteSlot = async (id) => {
    try {
      await timeSlotApi.remove(id)
      toast.info('Removed time slot.')
      await loadSlots()
    } catch (err) {
      toast.error(extractErrorMessage(err))
    }
  }

  if (loading) return <LoadingSpinner label="Loading scheduling configuration..." />

  const byDay = {}
  slots.forEach((s) => {
    if (!byDay[s.day]) byDay[s.day] = []
    byDay[s.day].push(s)
  })
  const orderedDays = Object.keys(byDay).sort(
    (a, b) => (WEEKDAY_ORDER[a] ?? 99) - (WEEKDAY_ORDER[b] ?? 99)
  )

  return (
    <div>
      <PageHeader
        title="Scheduling Configuration"
        description="Configure working days, daily slot intervals, duration, and break periods (FR04 — no hardcoded days or times)."
        actions={
          <button onClick={() => setAddModal(true)} className="btn-secondary">
            <Plus className="w-4 h-4" /> Add Single Slot
          </button>
        }
      />

      {/* Bulk Generator */}
      <form onSubmit={handleBulkConfigure} className="card p-5 mb-6 space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-base font-semibold text-slate-900">Quick Weekly Grid Builder</h2>
            <p className="text-xs text-slate-500">
              Regenerates the entire time-slot schedule. Note: resets instructor slot overrides.
            </p>
          </div>
          <button type="submit" disabled={saving} className="btn-primary">
            <RefreshCw className={`w-4 h-4 ${saving ? 'animate-spin' : ''}`} /> Apply Grid
          </button>
        </div>

        <div>
          <span className="label-text">Working Days</span>
          <div className="flex flex-wrap gap-2">
            {ALL_DAYS.map((day) => {
              const active = bulk.working_days.includes(day)
              return (
                <button
                  key={day}
                  type="button"
                  onClick={() => toggleDay(day)}
                  className={`px-3 py-1.5 rounded-lg text-xs font-semibold border transition-colors ${
                    active
                      ? 'bg-brand-600 text-white border-brand-600'
                      : 'bg-white text-slate-600 border-slate-200 hover:bg-slate-50'
                  }`}
                >
                  {day}
                </button>
              )
            })}
          </div>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div>
            <label className="label-text" htmlFor="b_start">First Slot Start</label>
            <input
              id="b_start"
              type="time"
              className="input-field"
              value={bulk.start_time}
              onChange={(e) => setBulk({ ...bulk, start_time: e.target.value })}
            />
          </div>
          <div>
            <label className="label-text" htmlFor="b_dur">Slot Duration (min)</label>
            <select
              id="b_dur"
              className="input-field"
              value={bulk.slot_duration_minutes}
              onChange={(e) => setBulk({ ...bulk, slot_duration_minutes: Number(e.target.value) })}
            >
              <option value={45}>45 minutes</option>
              <option value={60}>60 minutes</option>
              <option value={90}>90 minutes</option>
            </select>
          </div>
          <div>
            <label className="label-text" htmlFor="b_cnt">Teaching Slots / Day</label>
            <input
              id="b_cnt"
              type="number"
              min={4}
              max={10}
              className="input-field"
              value={bulk.slots_per_day}
              onChange={(e) => setBulk({ ...bulk, slots_per_day: Number(e.target.value) })}
            />
          </div>
          <div>
            <label className="label-text" htmlFor="b_brk">Break After Slot #</label>
            <div className="flex items-center gap-2">
              <input
                type="checkbox"
                checked={bulk.include_break}
                onChange={(e) => setBulk({ ...bulk, include_break: e.target.checked })}
                aria-label="Include break period"
                className="rounded border-slate-300 text-brand-600"
              />
              <input
                id="b_brk"
                type="number"
                min={1}
                max={8}
                disabled={!bulk.include_break}
                className="input-field"
                value={bulk.break_after_slot}
                onChange={(e) => setBulk({ ...bulk, break_after_slot: Number(e.target.value) })}
              />
            </div>
          </div>
        </div>
      </form>

      {/* Current Configured Slots */}
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
        {orderedDays.map((day) => (
          <div key={day} className="card p-4">
            <div className="flex items-center justify-between mb-3">
              <h3 className="font-semibold text-slate-900 flex items-center gap-2">
                <Clock className="w-4 h-4 text-brand-600" /> {day}
              </h3>
              <span className="text-xs text-slate-500">
                {byDay[day].filter((s) => !s.is_break).length} active slot(s)
              </span>
            </div>
            <div className="space-y-2">
              {byDay[day].map((slot) => (
                <div
                  key={slot.id}
                  className={`flex items-center justify-between px-3 py-2 rounded-lg border text-xs ${
                    slot.is_break
                      ? 'bg-amber-50 border-amber-200 text-amber-900'
                      : 'bg-slate-50 border-slate-200 text-slate-700'
                  }`}
                >
                  <div className="flex items-center gap-2">
                    {slot.is_break && <Coffee className="w-3.5 h-3.5 text-amber-600" />}
                    <span className="font-semibold">{slot.start_time}–{slot.end_time}</span>
                    <span className="text-slate-500">{slot.label}</span>
                  </div>
                  <div className="flex items-center gap-1.5">
                    {slot.is_break && (
                      <Badge className="bg-amber-100 text-amber-800 border-amber-300 text-[10px]">
                        Break
                      </Badge>
                    )}
                    <button
                      onClick={() => handleDeleteSlot(slot.id)}
                      className="text-slate-400 hover:text-red-600"
                      aria-label={`Delete ${slot.day} ${slot.start_time}`}
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        ))}
      </div>

      <Modal open={addModal} onClose={() => setAddModal(false)} title="Add Individual Time Slot">
        <form onSubmit={handleAddSingle} className="space-y-4">
          <div>
            <label className="label-text" htmlFor="ts_day">Day</label>
            <select
              id="ts_day"
              className="input-field"
              value={single.day}
              onChange={(e) => setSingle({ ...single, day: e.target.value })}
            >
              {ALL_DAYS.map((d) => (
                <option key={d} value={d}>{d}</option>
              ))}
            </select>
          </div>
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="label-text" htmlFor="ts_st">Start Time</label>
              <input
                id="ts_st"
                type="time"
                required
                className="input-field"
                value={single.start_time}
                onChange={(e) => setSingle({ ...single, start_time: e.target.value })}
              />
            </div>
            <div>
              <label className="label-text" htmlFor="ts_et">End Time</label>
              <input
                id="ts_et"
                type="time"
                required
                className="input-field"
                value={single.end_time}
                onChange={(e) => setSingle({ ...single, end_time: e.target.value })}
              />
            </div>
          </div>
          <div>
            <label className="label-text" htmlFor="ts_lbl">Label</label>
            <input
              id="ts_lbl"
              className="input-field"
              value={single.label}
              onChange={(e) => setSingle({ ...single, label: e.target.value })}
            />
          </div>
          <label className="flex items-center gap-2 cursor-pointer">
            <input
              type="checkbox"
              checked={single.is_break}
              onChange={(e) => setSingle({ ...single, is_break: e.target.checked })}
              className="rounded border-slate-300 text-brand-600"
            />
            <span className="text-sm text-slate-700">Mark as break period (non-schedulable)</span>
          </label>
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setAddModal(false)} className="btn-secondary">
              Cancel
            </button>
            <button type="submit" disabled={saving} className="btn-primary">
              Add Slot
            </button>
          </div>
        </form>
      </Modal>
    </div>
  )
}
