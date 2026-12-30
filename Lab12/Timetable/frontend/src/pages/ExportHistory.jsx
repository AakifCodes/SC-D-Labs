import React, { useEffect, useState } from 'react'
import { Download, FileSpreadsheet, FileText, ShieldCheck, Trash2, CheckCircle2, History } from 'lucide-react'
import { timetableApi, extractErrorMessage } from '../services/api'
import { PageHeader, Badge, LoadingSpinner, EmptyState, ConfirmDialog } from '../components/UI'
import { formatRelativeDate, statusBadgeClass } from '../utils/formatters'
import { useToast } from '../context/ToastContext'
import { useAuth } from '../context/AuthContext'

export default function ExportHistory() {
  const [versions, setVersions] = useState([])
  const [loading, setLoading] = useState(true)
  const [confirmDelete, setConfirmDelete] = useState(null)
  const toast = useToast()
  const { isAdmin } = useAuth()

  const download = (blob, filename) => {
    const url = window.URL.createObjectURL(blob)
    const link = document.createElement('a')
    link.href = url
    link.download = filename
    document.body.append(link)
    link.click()
    link.remove()
    window.setTimeout(() => window.URL.revokeObjectURL(url), 1000)
  }

  const handleExport = async (id, format) => {
    try {
      const file = format === 'csv'
        ? await timetableApi.downloadCsv(id)
        : await timetableApi.downloadPdf(id)
      download(file, `smart-timetable-${id}.${format}`)
    } catch (err) {
      toast.error(extractErrorMessage(err))
    }
  }

  const loadVersions = async () => {
    try {
      setVersions(await timetableApi.versions())
    } catch (err) {
      toast.error(extractErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadVersions()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const handleActivate = async (v) => {
    try {
      await timetableApi.activate(v.id)
      toast.success(`Activated "${v.name}".`)
      await loadVersions()
    } catch (err) {
      toast.error(extractErrorMessage(err))
    }
  }

  const handleApprove = async (v) => {
    try {
      await timetableApi.approve(v.id)
      toast.success(`Approved "${v.name}".`)
      await loadVersions()
    } catch (err) {
      toast.error(extractErrorMessage(err))
    }
  }

  const handleDelete = async () => {
    if (!confirmDelete) return
    try {
      await timetableApi.remove(confirmDelete.id)
      toast.success(`Deleted "${confirmDelete.name}".`)
      setConfirmDelete(null)
      await loadVersions()
    } catch (err) {
      toast.error(extractErrorMessage(err))
      setConfirmDelete(null)
    }
  }

  if (loading) return <LoadingSpinner label="Loading timetable history..." />

  return (
    <div>
      <PageHeader
        title="Export & History"
        description="Download CSV/PDF timetables, inspect saved versions, restore valid schedules, and approve conflict-free versions."
      />

      {versions.length === 0 ? (
        <EmptyState
          icon={History}
          title="No saved timetable versions"
          description="Generate a timetable to save, approve, and export it to CSV or PDF."
        />
      ) : (
        <div className="space-y-4">
          {versions.map((v) => (
            <div key={v.id} className="card p-5 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <h3 className="font-bold text-slate-900">#{v.id} — {v.name}</h3>
                  <Badge className={statusBadgeClass(v.status)}>{v.status.toUpperCase()}</Badge>
                  {v.is_active && (
                    <Badge className="bg-slate-900 text-white border-slate-900">ACTIVE</Badge>
                  )}
                  {v.is_approved && (
                    <Badge className="bg-emerald-600 text-white border-emerald-600 gap-1">
                      <CheckCircle2 className="w-3 h-3" /> APPROVED
                    </Badge>
                  )}
                </div>
                <p className="text-xs text-slate-500 mt-1">
                  {v.entry_count} session(s) • Quality {v.quality_score}/100 • {v.conflict_count} conflict(s) •{' '}
                  Strategy: {v.strategy} • Saved {formatRelativeDate(v.created_at)}
                </p>
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  onClick={() => handleExport(v.id, 'csv')}
                  className="btn-secondary text-xs py-1.5"
                >
                  <FileSpreadsheet className="w-4 h-4 text-emerald-600" /> CSV
                </button>
                <button
                  type="button"
                  onClick={() => handleExport(v.id, 'pdf')}
                  className="btn-secondary text-xs py-1.5"
                >
                  <FileText className="w-4 h-4 text-red-600" /> PDF
                </button>
                {isAdmin && !v.is_active && (
                  <button
                    onClick={() => handleActivate(v)}
                    className="btn-secondary text-xs py-1.5"
                  >
                    <Download className="w-3.5 h-3.5" /> Activate
                  </button>
                )}
                {isAdmin && !v.is_approved && (
                  <button
                    onClick={() => handleApprove(v)}
                    disabled={v.conflict_count > 0}
                    className="btn-primary text-xs py-1.5"
                    title={v.conflict_count > 0 ? 'Resolve conflicts first' : 'Approve timetable'}
                  >
                    <ShieldCheck className="w-3.5 h-3.5" /> Approve
                  </button>
                )}
                {isAdmin && (
                  <button
                    onClick={() => setConfirmDelete(v)}
                    className="p-2 rounded-lg text-slate-400 hover:bg-red-50 hover:text-red-600"
                    aria-label={`Delete version ${v.name}`}
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>
      )}

      {isAdmin && <ConfirmDialog
        open={Boolean(confirmDelete)}
        title="Delete Timetable Version"
        message={`Delete "${confirmDelete?.name}" and all of its scheduled entries?`}
        confirmLabel="Delete"
        onConfirm={handleDelete}
        onCancel={() => setConfirmDelete(null)}
      />}
    </div>
  )
}
