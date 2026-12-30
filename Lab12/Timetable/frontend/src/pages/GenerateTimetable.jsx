import React, { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import {
  Wand2,
  Loader2,
  CheckCircle2,
  AlertOctagon,
  Sliders,
  ArrowRight,
  Gauge,
} from 'lucide-react'
import { dashboardApi, timetableApi, extractErrorMessage } from '../services/api'
import { PageHeader, Badge } from '../components/UI'
import { useToast } from '../context/ToastContext'

export default function GenerateTimetable() {
  const [strategies, setStrategies] = useState([])
  const [summary, setSummary] = useState(null)
  const [form, setForm] = useState({
    name: '',
    description: '',
    strategy: 'balanced',
    time_limit_seconds: 15,
    compute_baseline: true,
  })
  const [running, setRunning] = useState(false)
  const [result, setResult] = useState(null)
  const [infeasible, setInfeasible] = useState(null)
  const navigate = useNavigate()
  const toast = useToast()

  useEffect(() => {
    Promise.all([timetableApi.strategies(), dashboardApi.summary()])
      .then(([strats, sum]) => {
        setStrategies(strats)
        setSummary(sum)
      })
      .catch((err) => toast.error(extractErrorMessage(err)))
  }, [toast])

  const handleGenerate = async (e) => {
    e.preventDefault()
    setRunning(true)
    setResult(null)
    setInfeasible(null)
    try {
      const res = await timetableApi.generate({
        ...form,
        time_limit_seconds: Number(form.time_limit_seconds),
      })
      setResult(res)
      toast.success(`Generated "${res.name}" (${res.solver_status}, ${res.conflict_count} conflicts).`)
    } catch (err) {
      const diagnostics = err.response?.data?.details?.diagnostics
      if (diagnostics?.length) {
        setInfeasible({
          message: extractErrorMessage(err),
          diagnostics,
        })
      } else {
        toast.error(extractErrorMessage(err))
      }
    } finally {
      setRunning(false)
    }
  }

  const selectedStrategy = strategies.find((s) => s.name === form.strategy)

  return (
    <div>
      <PageHeader
        title="Generate Timetable"
        description="Run the Google OR-Tools CP-SAT constraint solver to automatically schedule all courses while respecting Constraints C1–C6 and optimizing quality."
      />

      {/* Input Readiness Strip */}
      {summary && (
        <div className="grid grid-cols-2 sm:grid-cols-5 gap-3 mb-6">
          {[
            ['Courses', summary.totals.courses],
            ['Instructors', summary.totals.instructors],
            ['Classrooms', summary.totals.classrooms],
            ['Sections', summary.totals.sections],
            ['Active Slots', summary.totals.active_slots],
          ].map(([label, val]) => (
            <div key={label} className="card px-4 py-3 flex items-center justify-between">
              <span className="text-xs font-medium text-slate-500">{label}</span>
              <span className="text-base font-bold text-slate-900">{val}</span>
            </div>
          ))}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Form */}
        <form onSubmit={handleGenerate} className="lg:col-span-2 card p-6 space-y-5">
          <div className="flex items-center gap-2 text-slate-900 font-semibold">
            <Sliders className="w-4 h-4 text-brand-600" /> Solver Configuration
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="label-text" htmlFor="gen_name">Timetable Name (optional)</label>
              <input
                id="gen_name"
                className="input-field"
                placeholder="e.g. Fall 2026 Draft A"
                value={form.name}
                onChange={(e) => setForm({ ...form, name: e.target.value })}
              />
            </div>
            <div>
              <label className="label-text" htmlFor="gen_limit">Solver Time Limit (sec)</label>
              <input
                id="gen_limit"
                type="number"
                min={1}
                max={120}
                className="input-field"
                value={form.time_limit_seconds}
                onChange={(e) => setForm({ ...form, time_limit_seconds: e.target.value })}
              />
            </div>
          </div>

          <div>
            <span className="label-text">Optimization Strategy (Strategy Pattern)</span>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
              {strategies.map((s) => {
                const active = form.strategy === s.name
                return (
                  <button
                    key={s.name}
                    type="button"
                    onClick={() => setForm({ ...form, strategy: s.name })}
                    className={`text-left p-3.5 rounded-xl border transition-all ${
                      active
                        ? 'border-brand-600 bg-brand-50 ring-2 ring-brand-100'
                        : 'border-slate-200 bg-white hover:border-slate-300'
                    }`}
                  >
                    <p className={`text-sm font-semibold ${active ? 'text-brand-800' : 'text-slate-900'}`}>
                      {s.display_name}
                    </p>
                    <p className="mt-1 text-xs text-slate-500 leading-snug">{s.description}</p>
                  </button>
                )
              })}
            </div>
          </div>

          <label className="flex items-center gap-2.5 text-sm text-slate-700 cursor-pointer">
            <input
              type="checkbox"
              checked={form.compute_baseline}
              onChange={(e) => setForm({ ...form, compute_baseline: e.target.checked })}
              className="rounded border-slate-300 text-brand-600"
            />
            Compute unoptimized baseline score for before/after optimization comparison
          </label>

          <div className="pt-2">
            <button type="submit" disabled={running} className="btn-primary px-6 py-2.5">
              {running ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" /> Solving with OR-Tools CP-SAT...
                </>
              ) : (
                <>
                  <Wand2 className="w-4 h-4" /> Generate Weekly Timetable
                </>
              )}
            </button>
          </div>
        </form>

        {/* Weights Info Panel */}
        <div className="card p-5 space-y-4">
          <div className="flex items-center gap-2 font-semibold text-slate-900 text-sm">
            <Gauge className="w-4 h-4 text-brand-600" /> Hard vs. Soft Constraints
          </div>
          <div className="text-xs space-y-1.5 text-slate-600">
            <p className="font-semibold text-slate-800">Always Enforced (Hard):</p>
            <ul className="list-disc pl-4 space-y-1">
              <li>C1: No instructor time overlaps</li>
              <li>C2: No classroom time overlaps</li>
              <li>C3: No student section overlaps</li>
              <li>C4: Respect instructor availability</li>
              <li>C5: Classroom capacity ≥ section size</li>
              <li>C6: Labs placed in Laboratory rooms</li>
            </ul>
          </div>
          {selectedStrategy && (
            <div className="pt-3 border-t border-slate-100 text-xs">
              <p className="font-semibold text-slate-800 mb-2">
                Selected Weights ({selectedStrategy.display_name}):
              </p>
              <div className="space-y-1.5">
                {Object.entries(selectedStrategy.weights).map(([k, v]) => (
                  <div key={k} className="flex justify-between">
                    <span className="text-slate-500 capitalize">{k.replaceAll('_', ' ')}</span>
                    <span className="font-semibold text-slate-900">{v}</span>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>

      {/* Infeasible Alert */}
      {infeasible && (
        <div className="mt-6 card border-red-200 bg-red-50 p-5">
          <div className="flex items-start gap-3">
            <AlertOctagon className="w-5 h-5 text-red-600 mt-0.5 shrink-0" />
            <div>
              <h3 className="font-semibold text-red-900">Schedule Infeasible</h3>
              <p className="text-sm text-red-800 mt-1">{infeasible.message}</p>
              <ul className="mt-2 list-disc pl-5 text-sm text-red-700 space-y-1">
                {infeasible.diagnostics.map((d, idx) => (
                  <li key={idx}>{d}</li>
                ))}
              </ul>
            </div>
          </div>
        </div>
      )}

      {/* Success Result */}
      {result && (
        <div className="mt-6 card border-emerald-200 bg-emerald-50/60 p-6">
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div className="flex items-start gap-3">
              <CheckCircle2 className="w-6 h-6 text-emerald-600 shrink-0 mt-0.5" />
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <h3 className="text-lg font-bold text-slate-900">{result.name}</h3>
                  <Badge className="bg-emerald-100 text-emerald-800 border-emerald-200">
                    {result.solver_status}
                  </Badge>
                  <Badge className="bg-brand-100 text-brand-800 border-brand-200">
                    {result.conflict_count} conflicts
                  </Badge>
                </div>
                <p className="text-sm text-slate-600 mt-1">
                  Scheduled <strong>{result.entries.length}</strong> sessions in{' '}
                  <strong>{result.solve_time_ms} ms</strong>. Independently verified against all 6 hard constraints.
                </p>
              </div>
            </div>
            <div className="flex gap-2">
              <button onClick={() => navigate('/timetable')} className="btn-primary">
                View Timetable <ArrowRight className="w-4 h-4" />
              </button>
              <Link to="/export" className="btn-secondary">
                Export
              </Link>
            </div>
          </div>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 mt-5">
            <div className="bg-white rounded-xl p-3.5 border border-emerald-200">
              <p className="text-xs text-slate-500">Quality Score</p>
              <p className="text-xl font-bold text-emerald-700">{result.quality_score}/100</p>
            </div>
            <div className="bg-white rounded-xl p-3.5 border border-emerald-200">
              <p className="text-xs text-slate-500">Baseline Score</p>
              <p className="text-xl font-bold text-slate-800">
                {result.baseline_score != null ? `${result.baseline_score}/100` : 'N/A'}
              </p>
            </div>
            <div className="bg-white rounded-xl p-3.5 border border-emerald-200">
              <p className="text-xs text-slate-500">Student Gaps</p>
              <p className="text-xl font-bold text-slate-800">
                {result.quality_metrics?.section_gaps ?? 0}
              </p>
            </div>
            <div className="bg-white rounded-xl p-3.5 border border-emerald-200">
              <p className="text-xs text-slate-500">Preferred Slot Rate</p>
              <p className="text-xl font-bold text-slate-800">
                {result.quality_metrics?.preferred_rate_pct ?? 0}%
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
