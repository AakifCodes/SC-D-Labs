import axios from 'axios'

export const api = axios.create({
  baseURL: '/api',
  timeout: 60000,
  headers: {
    'Content-Type': 'application/json',
  },
})

api.interceptors.request.use((config) => {
  const token = window.sessionStorage.getItem('accessToken')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

export function extractErrorMessage(err) {
  if (!err) return 'An unexpected error occurred.'
  const data = err.response?.data
  if (typeof data?.detail === 'string') return data.detail
  if (Array.isArray(data?.detail)) {
    return data.detail.map((d) => `${d.loc?.slice(-1)[0] || 'field'}: ${d.msg}`).join('; ')
  }
  if (err.message) return err.message
  return 'Request failed.'
}

export const authApi = {
  login: (credentials) => api.post('/auth/login', credentials).then((r) => r.data),
  signup: (credentials) => api.post('/auth/signup', credentials).then((r) => r.data),
  me: () => api.get('/auth/me').then((r) => r.data),
  logout: () => api.post('/auth/logout'),
}

export const dashboardApi = {
  summary: () => api.get('/dashboard').then((r) => r.data),
  health: () => api.get('/health').then((r) => r.data),
}

export const sectionApi = {
  list: () => api.get('/sections').then((r) => r.data),
  create: (data) => api.post('/sections', data).then((r) => r.data),
  update: (id, data) => api.put(`/sections/${id}`, data).then((r) => r.data),
  remove: (id) => api.delete(`/sections/${id}`),
}

export const classroomApi = {
  list: () => api.get('/classrooms').then((r) => r.data),
  create: (data) => api.post('/classrooms', data).then((r) => r.data),
  update: (id, data) => api.put(`/classrooms/${id}`, data).then((r) => r.data),
  remove: (id) => api.delete(`/classrooms/${id}`),
}

export const instructorApi = {
  list: () => api.get('/instructors').then((r) => r.data),
  create: (data) => api.post('/instructors', data).then((r) => r.data),
  update: (id, data) => api.put(`/instructors/${id}`, data).then((r) => r.data),
  updateAvailability: (id, rules) => api.put(`/instructors/${id}/availability`, rules).then((r) => r.data),
  remove: (id) => api.delete(`/instructors/${id}`),
}

export const courseApi = {
  list: (search = '') =>
    api.get('/courses', { params: search ? { search } : {} }).then((r) => r.data),
  create: (data) => api.post('/courses', data).then((r) => r.data),
  update: (id, data) => api.put(`/courses/${id}`, data).then((r) => r.data),
  remove: (id) => api.delete(`/courses/${id}`),
}

export const timeSlotApi = {
  list: () => api.get('/time-slots').then((r) => r.data),
  create: (data) => api.post('/time-slots', data).then((r) => r.data),
  update: (id, data) => api.put(`/time-slots/${id}`, data).then((r) => r.data),
  remove: (id) => api.delete(`/time-slots/${id}`),
  configure: (payload) => api.post('/time-slots/configure', payload).then((r) => r.data),
}

export const timetableApi = {
  strategies: () => api.get('/timetable/strategies').then((r) => r.data),
  versions: () => api.get('/timetable/versions').then((r) => r.data),
  active: () => api.get('/timetable/active').then((r) => r.data),
  getVersion: (id) => api.get(`/timetable/versions/${id}`).then((r) => r.data),
  generate: (payload) => api.post('/timetable/generate', payload).then((r) => r.data),
  validate: (id) => api.post(`/timetable/versions/${id}/validate`).then((r) => r.data),
  approve: (id) => api.post(`/timetable/versions/${id}/approve`).then((r) => r.data),
  activate: (id) => api.post(`/timetable/versions/${id}/activate`).then((r) => r.data),
  remove: (id) => api.delete(`/timetable/versions/${id}`),
  editEntry: (versionId, entryId, payload) =>
    api.put(`/timetable/versions/${versionId}/entries/${entryId}`, payload).then((r) => r.data),
  csvUrl: (id) => `/api/timetable/versions/${id}/export/csv`,
  pdfUrl: (id) => `/api/timetable/versions/${id}/export/pdf`,
  downloadCsv: (id) =>
    api.get(`/timetable/versions/${id}/export/csv`, { responseType: 'blob' }).then((r) => r.data),
  downloadPdf: (id) =>
    api.get(`/timetable/versions/${id}/export/pdf`, { responseType: 'blob' }).then((r) => r.data),
}

export const aiApi = {
  status: () => api.get('/ai/status').then((r) => r.data),
  propose: (prompt, versionId = null) =>
    api.post('/ai/propose', { prompt, version_id: versionId }).then((r) => r.data),
  apply: (proposalId, confirmed = true) =>
    api.post('/ai/apply', { proposal_id: proposalId, confirmed }).then((r) => r.data),
}

export const settingsApi = {
  get: () => api.get('/settings').then((r) => r.data),
  update: (key, value, description = null) =>
    api.put(`/settings/${key}`, { value, description }).then((r) => r.data),
  resetDemo: () => api.post('/demo/reset').then((r) => r.data),
  createConflictDemo: () => api.post('/demo/conflict-scenario').then((r) => r.data),
}
