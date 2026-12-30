import React, { Suspense, lazy } from 'react'
import { BrowserRouter, Routes, Route, Navigate, Outlet } from 'react-router-dom'
import AppLayout from './layouts/AppLayout'
import AuthPage from './pages/AuthPage'
import { AuthProvider, useAuth } from './context/AuthContext'
import { ToastProvider } from './context/ToastContext'
import { LoadingSpinner } from './components/UI'

// Lazy-load pages to keep initial bundle lean (Phase 8 Frontend Optimization)
const Dashboard = lazy(() => import('./pages/Dashboard'))
const Courses = lazy(() => import('./pages/Courses'))
const Instructors = lazy(() => import('./pages/Instructors'))
const Classrooms = lazy(() => import('./pages/Classrooms'))
const Sections = lazy(() => import('./pages/Sections'))
const SchedulingConfig = lazy(() => import('./pages/SchedulingConfig'))
const GenerateTimetable = lazy(() => import('./pages/GenerateTimetable'))
const TimetableViewer = lazy(() => import('./pages/TimetableViewer'))
const AIAssistant = lazy(() => import('./pages/AIAssistant'))
const ConflictReports = lazy(() => import('./pages/ConflictReports'))
const ExportHistory = lazy(() => import('./pages/ExportHistory'))
const Settings = lazy(() => import('./pages/Settings'))

function RequireAuth() {
  const { user, loading } = useAuth()
  if (loading) return <LoadingSpinner label="Checking your session..." />
  return user ? <Outlet /> : <Navigate to="/login" replace />
}

function RequireAdmin({ children }) {
  const { isAdmin } = useAuth()
  return isAdmin ? children : <Navigate to="/" replace />
}

export default function App() {
  return (
    <ToastProvider>
      <AuthProvider>
        <BrowserRouter>
          <Suspense fallback={<LoadingSpinner label="Loading page..." />}>
            <Routes>
              <Route path="/login" element={<AuthPage />} />
              <Route path="/signup" element={<AuthPage signup />} />
              <Route element={<RequireAuth />}>
                <Route element={<AppLayout />}>
                  <Route path="/" element={<Dashboard />} />
                  <Route path="/timetable" element={<TimetableViewer />} />
                  <Route path="/conflicts" element={<ConflictReports />} />
                  <Route path="/export" element={<ExportHistory />} />
                  <Route path="/courses" element={<RequireAdmin><Courses /></RequireAdmin>} />
                  <Route path="/instructors" element={<RequireAdmin><Instructors /></RequireAdmin>} />
                  <Route path="/classrooms" element={<RequireAdmin><Classrooms /></RequireAdmin>} />
                  <Route path="/sections" element={<RequireAdmin><Sections /></RequireAdmin>} />
                  <Route path="/scheduling-config" element={<RequireAdmin><SchedulingConfig /></RequireAdmin>} />
                  <Route path="/generate" element={<RequireAdmin><GenerateTimetable /></RequireAdmin>} />
                  <Route path="/ai-assistant" element={<RequireAdmin><AIAssistant /></RequireAdmin>} />
                  <Route path="/settings" element={<RequireAdmin><Settings /></RequireAdmin>} />
                  <Route path="*" element={<Navigate to="/" replace />} />
                </Route>
              </Route>
            </Routes>
          </Suspense>
        </BrowserRouter>
      </AuthProvider>
    </ToastProvider>
  )
}
