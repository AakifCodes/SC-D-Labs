import React, { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import {
  BookOpen,
  Users,
  Building2,
  GraduationCap,
  AlertOctagon,
  Wand2,
  CheckCircle2,
  Gauge,
  Activity,
  CalendarDays,
} from 'lucide-react'
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from 'recharts'
import { dashboardApi, extractErrorMessage } from '../services/api'
import { PageHeader, StatCard, Badge, LoadingSpinner } from '../components/UI'
import { formatRelativeDate, statusBadgeClass } from '../utils/formatters'
import { useToast } from '../context/ToastContext'
import { useAuth } from '../context/AuthContext'

export default function Dashboard() {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const toast = useToast()
  const { isAdmin } = useAuth()

  useEffect(() => {
    let active = true
    dashboardApi
      .summary()
      .then((res) => {
        if (active) setData(res)
      })
      .catch((err) => toast.error(extractErrorMessage(err)))
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [toast])

  if (loading) return <LoadingSpinner label="Loading university dashboard..." />
  if (!data) return null

  const { totals, active_timetable: activeTT, room_utilization: roomUtil, day_distribution: dayDist, recent_activities: activities } = data

  return (
    <div>
      <PageHeader
        title="Dashboard"
        description="Live overview of academic resources, scheduling health, room utilization, and recent activity."
        actions={
          <>
            <Link to="/timetable" className="btn-secondary">
              <CalendarDays className="w-4 h-4" /> View Timetable
            </Link>
            {isAdmin && (
              <Link to="/generate" className="btn-primary">
                <Wand2 className="w-4 h-4" /> Generate Timetable
              </Link>
            )}
          </>
        }
      />

      {/* Top KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
        <StatCard
          label="Total Courses"
          value={totals.courses}
          subtext={`${totals.lab_courses} laboratory course(s)`}
          icon={BookOpen}
          tone="brand"
        />
        <StatCard
          label="Instructors"
          value={totals.instructors}
          subtext={`${totals.active_slots} active weekly slots`}
          icon={Users}
          tone="violet"
        />
        <StatCard
          label="Classrooms"
          value={totals.classrooms}
          subtext={`${totals.lab_rooms} lab room(s) • ${totals.avg_room_utilization_pct}% avg use`}
          icon={Building2}
          tone="slate"
        />
        <StatCard
          label="Student Sections"
          value={totals.sections}
          subtext={`${totals.timetable_versions} saved version(s)`}
          icon={GraduationCap}
          tone="emerald"
        />
      </div>

      {/* Active Timetable Status Banner */}
      <div className="card p-5 mb-6 flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="flex items-start gap-3.5">
          <div
            className={`p-2.5 rounded-xl shrink-0 ${
              !activeTT
                ? 'bg-slate-100 text-slate-600'
                : activeTT.conflict_count > 0
                  ? 'bg-red-50 text-red-600'
                  : 'bg-emerald-50 text-emerald-600'
            }`}
          >
            {!activeTT ? (
              <Gauge className="w-5 h-5" />
            ) : activeTT.conflict_count > 0 ? (
              <AlertOctagon className="w-5 h-5" />
            ) : (
              <CheckCircle2 className="w-5 h-5" />
            )}
          </div>
          <div>
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="font-semibold text-slate-900">
                {activeTT ? activeTT.name : 'No timetable generated yet'}
              </h2>
              {activeTT && (
                <Badge className={statusBadgeClass(activeTT.status)}>
                  {activeTT.status.toUpperCase()}
                </Badge>
              )}
              {activeTT?.is_approved && (
                <Badge className="bg-emerald-600 text-white border-emerald-600">APPROVED</Badge>
              )}
            </div>
            <p className="mt-1 text-sm text-slate-600">
              {activeTT
                ? `${activeTT.entry_count} scheduled session(s) • Quality ${activeTT.quality_score}/100${
                    activeTT.baseline_score != null ? ` (baseline ${activeTT.baseline_score})` : ''
                  } • ${activeTT.conflict_count} conflict(s) • Solved in ${activeTT.solve_time_ms} ms (${activeTT.solver_status})`
                : isAdmin
                  ? 'Use OR-Tools CP-SAT to automatically generate a conflict-free weekly timetable from your seeded sample data.'
                  : 'An administrator has not generated a timetable yet.'}
            </p>
          </div>
        </div>
        <div className="flex gap-2 shrink-0">
          {activeTT?.conflict_count > 0 ? (
            <Link to="/conflicts" className="btn-danger">
              Review Conflicts ({activeTT.conflict_count})
            </Link>
          ) : activeTT ? (
            <Link to="/timetable" className="btn-secondary">
              Open Weekly Grid
            </Link>
          ) : isAdmin ? (
            <Link to="/generate" className="btn-primary">
              Generate Now
            </Link>
          ) : null}
        </div>
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
        <div className="card p-5">
          <h3 className="text-sm font-semibold text-slate-900 mb-1">Classroom Utilization (%)</h3>
          <p className="text-xs text-slate-500 mb-4">
            Percentage of active weekly time slots booked per classroom
          </p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={roomUtil} margin={{ top: 5, right: 12, left: -12, bottom: 5 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="room" tick={{ fontSize: 12, fill: '#475569' }} />
                <YAxis domain={[0, 100]} tick={{ fontSize: 12, fill: '#475569' }} unit="%" />
                <Tooltip
                  formatter={(v) => [`${v}%`, 'Utilization']}
                  contentStyle={{ borderRadius: 10, borderColor: '#cbd5e1', fontSize: 12 }}
                />
                <Bar dataKey="utilization_pct" fill="#4f46e5" radius={[6, 6, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="card p-5">
          <h3 className="text-sm font-semibold text-slate-900 mb-1">Sessions by Day</h3>
          <p className="text-xs text-slate-500 mb-4">
            Weekly distribution of scheduled classes across working days
          </p>
          <div className="h-64">
            {dayDist.length > 0 ? (
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={dayDist} margin={{ top: 5, right: 12, left: -12, bottom: 5 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="day" tick={{ fontSize: 12, fill: '#475569' }} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 12, fill: '#475569' }} />
                  <Tooltip contentStyle={{ borderRadius: 10, borderColor: '#cbd5e1', fontSize: 12 }} />
                  <Bar dataKey="sessions" fill="#0d9488" radius={[6, 6, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <div className="h-full flex items-center justify-center text-sm text-slate-400">
                Generate a timetable to view weekly distribution.
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Recent Activities */}
      <div className="card p-5">
        <div className="flex items-center gap-2 mb-4">
          <Activity className="w-4 h-4 text-brand-600" />
          <h3 className="text-sm font-semibold text-slate-900">Recent Activities</h3>
        </div>
        {activities.length === 0 ? (
          <p className="text-sm text-slate-500">No recent activity logged yet.</p>
        ) : (
          <div className="divide-y divide-slate-100">
            {activities.map((a) => (
              <div key={a.id} className="py-2.5 flex items-center justify-between gap-4 text-sm">
                <div className="flex items-center gap-2.5 min-w-0">
                  <span
                    className={`w-2 h-2 rounded-full shrink-0 ${
                      a.severity === 'success'
                        ? 'bg-emerald-500'
                        : a.severity === 'warning'
                          ? 'bg-amber-500'
                          : a.severity === 'error'
                            ? 'bg-red-500'
                            : 'bg-brand-500'
                    }`}
                  />
                  <span className="text-slate-700 truncate">{a.message}</span>
                </div>
                <span className="text-xs text-slate-400 shrink-0">
                  {formatRelativeDate(a.created_at)}
                </span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
