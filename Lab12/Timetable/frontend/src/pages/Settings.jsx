import React, { useEffect, useState } from 'react'
import { Database, Sparkles, RotateCcw, Save, Info } from 'lucide-react'
import { settingsApi, extractErrorMessage } from '../services/api'
import { PageHeader, Badge, LoadingSpinner, ConfirmDialog } from '../components/UI'
import { useToast } from '../context/ToastContext'

export default function Settings() {
  const [data, setData] = useState(null)
  const [edits, setEdits] = useState({})
  const [loading, setLoading] = useState(true)
  const [confirmReset, setConfirmReset] = useState(false)
  const [resetting, setResetting] = useState(false)
  const toast = useToast()

  const loadSettings = async () => {
    try {
      const res = await settingsApi.get()
      setData(res)
      const map = {}
      res.custom_settings.forEach((s) => {
        map[s.key] = s.value
      })
      setEdits(map)
    } catch (err) {
      toast.error(extractErrorMessage(err))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadSettings()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const saveKey = async (key, desc) => {
    try {
      await settingsApi.update(key, edits[key] ?? '', desc)
      toast.success(`Saved setting "${key}".`)
      await loadSettings()
    } catch (err) {
      toast.error(extractErrorMessage(err))
    }
  }

  const handleResetDemo = async () => {
    setResetting(true)
    try {
      await settingsApi.resetDemo()
      toast.success('Restored original sample university dataset.')
      setConfirmReset(false)
    } catch (err) {
      toast.error(extractErrorMessage(err))
    } finally {
      setResetting(false)
    }
  }

  if (loading) return <LoadingSpinner label="Loading settings..." />
  if (!data) return null

  return (
    <div className="space-y-6">
      <PageHeader
        title="Settings"
        description="Inspect database location, AI provider status, application metadata, and demonstration dataset controls."
      />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card p-5 space-y-3">
          <div className="flex items-center gap-2 font-semibold text-slate-900">
            <Database className="w-4 h-4 text-brand-600" /> Database & Application
          </div>
          <div className="text-sm space-y-2">
            <div className="flex justify-between gap-2">
              <span className="text-slate-500">Application</span>
              <span className="font-medium text-slate-900">{data.application.name}</span>
            </div>
            <div className="flex justify-between gap-2">
              <span className="text-slate-500">Version</span>
              <span className="font-medium text-slate-900">v{data.application.version}</span>
            </div>
            <div className="flex justify-between gap-2">
              <span className="text-slate-500">Default Strategy</span>
              <span className="font-medium text-slate-900">{data.application.default_strategy}</span>
            </div>
            <div className="pt-2 border-t border-slate-100">
              <span className="text-xs text-slate-500 block">Persistent SQLite Database URL</span>
              <code className="text-xs text-slate-700 break-all">{data.application.database_url}</code>
            </div>
          </div>
        </div>

        <div className="card p-5 space-y-3">
          <div className="flex items-center gap-2 font-semibold text-slate-900">
            <Sparkles className="w-4 h-4 text-brand-600" /> AI Integration Status
          </div>
          <div className="flex items-center gap-2">
            <Badge
              className={
                data.ai.is_fallback
                  ? 'bg-amber-50 text-amber-800 border-amber-300'
                  : 'bg-emerald-50 text-emerald-800 border-emerald-300'
              }
            >
              {data.ai.mode_label}
            </Badge>
          </div>
          <div className="text-sm space-y-1.5 text-slate-600">
            <p>Configured provider: <code>{data.ai.configured_provider}</code></p>
            <p>OpenAI key configured: <strong>{data.ai.openai_key_present ? 'Yes' : 'No'}</strong></p>
            <p>Gemini key configured: <strong>{data.ai.gemini_key_present ? 'Yes' : 'No'}</strong></p>
            <p className="text-xs text-slate-500 pt-1">
              Set keys in your local <code>.env</code> file (never commit secrets). Without a key,
              the app safely uses a clearly labeled offline rule-based fallback mode.
            </p>
          </div>
        </div>
      </div>

      {/* Custom Settings */}
      <div className="card p-5 space-y-4">
        <div className="flex items-center gap-2 font-semibold text-slate-900">
          <Info className="w-4 h-4 text-brand-600" /> Institution & Export Preferences
        </div>
        <div className="space-y-3">
          {data.custom_settings.map((s) => (
            <div key={s.key} className="flex flex-col sm:flex-row sm:items-center gap-3">
              <div className="sm:w-64">
                <p className="text-sm font-semibold text-slate-800">{s.key}</p>
                <p className="text-xs text-slate-500">{s.description}</p>
              </div>
              <input
                className="input-field flex-1"
                value={edits[s.key] ?? ''}
                onChange={(e) => setEdits({ ...edits, [s.key]: e.target.value })}
                aria-label={s.key}
              />
              <button
                onClick={() => saveKey(s.key, s.description)}
                className="btn-secondary shrink-0"
              >
                <Save className="w-4 h-4" /> Save
              </button>
            </div>
          ))}
        </div>
      </div>

      {/* Reset Demo Data */}
      <div className="card p-5 border-amber-200 bg-amber-50/40 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h3 className="font-semibold text-slate-900">Reset Demonstration Data</h3>
          <p className="text-xs text-slate-600 mt-0.5">
            Clears current courses, instructors, rooms, sections, time slots, and saved timetables,
            then reloads the original dataset from <code>data/sample_data.json</code>.
          </p>
        </div>
        <button
          onClick={() => setConfirmReset(true)}
          disabled={resetting}
          className="btn-danger shrink-0"
        >
          <RotateCcw className="w-4 h-4" /> Reset Sample Data
        </button>
      </div>

      <ConfirmDialog
        open={confirmReset}
        title="Reset Sample Dataset"
        message="This will remove all current records and saved timetables and restore data/sample_data.json. Continue?"
        confirmLabel="Reset Everything"
        onConfirm={handleResetDemo}
        onCancel={() => setConfirmReset(false)}
      />
    </div>
  )
}
