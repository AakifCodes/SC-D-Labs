import React, { useEffect, useState } from 'react'
import { AlertOctagon, CheckCircle2, RefreshCw, FlaskConical } from 'lucide-react'
import { timetableApi, settingsApi, extractErrorMessage } from '../services/api'
import { PageHeader, Badge, LoadingSpinner, EmptyState } from '../components/UI'
import { conflictTypeLabel } from '../utils/formatters'
import { useToast } from '../context/ToastContext'
import { useAuth } from '../context/AuthContext'

export default function ConflictReports() {
  const [timetable, setTimetable] = useState(null)
  const [report, setReport] = useState(null)
  const [loading, setLoading] = useState(true)
  const [busy, setBusy] = useState(false)
  const toast = useToast()
  const { isAdmin } = useAuth()

  const loadActive = async () => {
    try {
      const active = await timetableApi.active()
      if (active?.id) {
        setTimetable(active)
        setReport(active.validation)
      } else {
        setTimetable(null)
        setReport(null)
      }
    } catch (err) {
      toast.error(extractErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadActive()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const runValidation = async () => {
    if (!timetable) return
    setBusy(true)
    try {
      const rep = await timetableApi.validate(timetable.id)
      setReport(rep)
      toast.info(
        rep.is_valid
          ? 'Validation passed with 0 conflicts!'
          : `Detected ${rep.conflict_count} conflict(s).`
      )
    } catch (err) {
      toast.error(extractErrorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  const loadConflictDemo = async () => {
    setBusy(true)
    try {
      const demo = await settingsApi.createConflictDemo()
      setTimetable(demo)
      setReport(demo.validation)
      toast.info(`Loaded demo conflict scenario (${demo.conflict_count} conflicts detected).`)
    } catch (err) {
      toast.error(extractErrorMessage(err))
    } finally {
      setBusy(false)
    }
  }

  if (loading) return <LoadingSpinner label="Running conflict analysis..." />

  return (
    <div>
      <PageHeader
        title="Conflict Reports"
        description="Independent validation report checking all six mandatory hard constraints and partial time-interval overlaps."
        actions={isAdmin ? (
          <>
            <button onClick={loadConflictDemo} disabled={busy} className="btn-secondary">
              <FlaskConical className="w-4 h-4" /> Load Demo Conflicts
            </button>
            {timetable && (
              <button onClick={runValidation} disabled={busy} className="btn-primary">
                <RefreshCw className={`w-4 h-4 ${busy ? 'animate-spin' : ''}`} /> Re-Validate
              </button>
            )}
          </>
        ) : null}
      />

      {!timetable || !report ? (
        <EmptyState
          icon={AlertOctagon}
          title="No active timetable to validate"
          description="Generate a timetable or click 'Load Demo Conflicts' to see the validator detect C1–C6 conflicts and partial overlaps."
        />
      ) : (
        <div className="space-y-5">
          <div
            className={`card p-5 border ${
              report.is_valid
                ? 'bg-emerald-50 border-emerald-200'
                : 'bg-red-50 border-red-200'
            }`}
          >
            <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
              <div className="flex items-center gap-3">
                {report.is_valid ? (
                  <CheckCircle2 className="w-6 h-6 text-emerald-600" />
                ) : (
                  <AlertOctagon className="w-6 h-6 text-red-600" />
                )}
                <div>
                  <h2 className="font-bold text-slate-900">
                    {timetable.name} —{' '}
                    {report.is_valid
                      ? 'VALID (0 Hard Conflicts)'
                      : `INVALID (${report.conflict_count} Conflict(s))`}
                  </h2>
                  <p className="text-xs text-slate-600 mt-0.5">
                    Checked rules: {report.checked_rules.join(' • ')}
                  </p>
                </div>
              </div>
              {!report.is_valid && (
                <Badge className="bg-red-600 text-white border-red-600">
                  APPROVAL BLOCKED
                </Badge>
              )}
            </div>
          </div>

          {report.conflicts.length > 0 && (
            <div className="space-y-3">
              {report.conflicts.map((c, idx) => (
                <div key={idx} className="card p-4 border-l-4 border-l-red-500">
                  <div className="flex flex-wrap items-center gap-2 mb-1.5">
                    <Badge className="bg-red-50 text-red-800 border-red-200">
                      {conflictTypeLabel(c.conflict_type)}
                    </Badge>
                    {c.day && (
                      <Badge className="bg-slate-100 text-slate-700 border-slate-200">
                        {c.day} {c.time_range ? `• ${c.time_range}` : ''}
                      </Badge>
                    )}
                    {c.course_codes?.map((code) => (
                      <Badge key={code} className="bg-brand-50 text-brand-700 border-brand-200">
                        {code}
                      </Badge>
                    ))}
                  </div>
                  <p className="text-sm font-medium text-slate-900">{c.message}</p>
                  {c.suggestion && (
                    <p className="mt-1.5 text-xs text-slate-600">
                      <strong>Suggested resolution:</strong> {c.suggestion}
                    </p>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  )
}
