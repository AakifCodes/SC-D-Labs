import React, { Suspense, lazy } from 'react'
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import AppLayout from './layouts/AppLayout'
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

export default function App() {
  return (
    <ToastProvider>
      <BrowserRouter>
        <Suspense fallback={<LoadingSpinner label="Loading page..." />}>
          <Routes>
            <Route element={<AppLayout />}>
              <Route path="/" element={<Dashboard />} />
              <Route path="/courses" element={<Courses />} />
              <Route path="/instructors" element={<Instructors />} />
              <Route path="/classrooms" element={<Classrooms />} />
              <Route path="/sections" element={<Sections />} />
              <Route path="/scheduling-config" element={<SchedulingConfig />} />
              <Route path="/generate" element={<GenerateTimetable />} />
              <Route path="/timetable" element={<TimetableViewer />} />
              <Route path="/ai-assistant" element={<AIAssistant />} />
              <Route path="/conflicts" element={<ConflictReports />} />
              <Route path="/export" element={<ExportHistory />} />
              <Route path="/settings" element={<Settings />} />
              <Route path="*" element={<Navigate to="/" replace />} />
            </Route>
          </Routes>
        </Suspense>
      </BrowserRouter>
    </ToastProvider>
  )
}
