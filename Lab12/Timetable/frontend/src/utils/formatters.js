export const WEEKDAY_ORDER = {
  Monday: 0,
  Tuesday: 1,
  Wednesday: 2,
  Thursday: 3,
  Friday: 4,
  Saturday: 5,
  Sunday: 6,
}

export function toMinutes(timeStr) {
  if (!timeStr) return 0
  const [h, m] = timeStr.split(':').map(Number)
  return h * 60 + m
}

export function formatRelativeDate(isoStr) {
  if (!isoStr) return ''
  try {
    return new Date(isoStr).toLocaleString(undefined, {
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    })
  } catch {
    return isoStr
  }
}

export function statusBadgeClass(status) {
  switch (status) {
    case 'approved':
      return 'bg-emerald-100 text-emerald-800 border-emerald-200'
    case 'valid':
      return 'bg-brand-100 text-brand-800 border-brand-200'
    case 'invalid':
    case 'infeasible':
      return 'bg-red-100 text-red-800 border-red-200'
    default:
      return 'bg-slate-100 text-slate-700 border-slate-200'
  }
}

const COURSE_COLORS = [
  'bg-indigo-50 border-indigo-200 text-indigo-900',
  'bg-sky-50 border-sky-200 text-sky-900',
  'bg-emerald-50 border-emerald-200 text-emerald-900',
  'bg-amber-50 border-amber-200 text-amber-900',
  'bg-purple-50 border-purple-200 text-purple-900',
  'bg-rose-50 border-rose-200 text-rose-900',
  'bg-teal-50 border-teal-200 text-teal-900',
]

export function courseColorClass(code, isLab) {
  if (isLab) return 'bg-violet-50 border-violet-300 text-violet-950'
  let hash = 0
  for (let i = 0; i < (code || '').length; i += 1) {
    hash = code.charCodeAt(i) + ((hash << 5) - hash)
  }
  return COURSE_COLORS[Math.abs(hash) % COURSE_COLORS.length]
}

export function conflictTypeLabel(type) {
  const map = {
    instructor_conflict: 'C1: Instructor Conflict',
    classroom_conflict: 'C2: Classroom Conflict',
    student_section_conflict: 'C3: Student Section Conflict',
    instructor_availability: 'C4: Instructor Availability',
    classroom_capacity: 'C5: Classroom Capacity',
    lab_requirement: 'C6: Laboratory Requirement',
  }
  return map[type] || type
}
