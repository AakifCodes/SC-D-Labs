import React from 'react'
import { beforeEach, describe, it, expect, vi } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import userEvent from '@testing-library/user-event'
import { ToastProvider } from '../context/ToastContext'
import { AuthProvider } from '../context/AuthContext'
import AIAssistant from '../pages/AIAssistant'
import AuthPage from '../pages/AuthPage'
import { PageHeader, StatCard, Badge } from '../components/UI'
import { authApi } from '../services/api'

vi.mock('../services/api', () => ({
  authApi: {
    login: vi.fn(),
    signup: vi.fn(),
    me: vi.fn(),
    logout: vi.fn(),
  },
  aiApi: {
    status: vi.fn().mockResolvedValue({
      configured_provider: 'fallback',
      active_provider: 'fallback',
      is_fallback: true,
      mode_label: 'Demo / Fallback Mode (Offline Rule-Based)',
      openai_key_present: false,
      gemini_key_present: false,
    }),
    propose: vi.fn(),
    apply: vi.fn(),
  },
  extractErrorMessage: (err) => err?.message || 'Error',
}))

beforeEach(() => {
  window.sessionStorage.clear()
  vi.clearAllMocks()
})

describe('UI Components & AI Assistant Honesty Badge', () => {
  it('renders PageHeader and StatCard correctly', () => {
    render(
      <div>
        <PageHeader title="University Timetable" description="Test description" />
        <StatCard label="Total Courses" value={10} subtext="3 lab courses" />
        <Badge>VALID</Badge>
      </div>
    )
    expect(screen.getByText('University Timetable')).toBeInTheDocument()
    expect(screen.getByText('Total Courses')).toBeInTheDocument()
    expect(screen.getByText('10')).toBeInTheDocument()
    expect(screen.getByText('VALID')).toBeInTheDocument()
  })

  it('displays explicit Offline Demo / Fallback Mode banner when no LLM key is configured', async () => {
    render(
      <ToastProvider>
        <MemoryRouter>
          <AIAssistant />
        </MemoryRouter>
      </ToastProvider>
    )
    expect(await screen.findByText(/Offline Demo \/ Fallback Mode Active/i)).toBeInTheDocument()
    expect(screen.getByPlaceholderText(/Move SE201 to Tuesday morning/i)).toBeInTheDocument()
  })

  it('creates a viewer account from the sign-up form and saves its bearer session', async () => {
    const user = userEvent.setup()
    authApi.signup.mockResolvedValue({
      access_token: 'new-viewer-session-token',
      user: { id: 3, name: 'Student Viewer', email: 'student@example.com', role: 'viewer' },
    })

    render(
      <AuthProvider>
        <MemoryRouter>
          <AuthPage signup />
        </MemoryRouter>
      </AuthProvider>
    )

    await user.type(await screen.findByLabelText('Name'), 'Student Viewer')
    await user.type(screen.getByLabelText('Email'), 'student@example.com')
    await user.type(screen.getByLabelText(/Password/), 'LongViewerPass123!')
    await user.click(screen.getByRole('button', { name: 'Create viewer account' }))

    await waitFor(() => {
      expect(authApi.signup).toHaveBeenCalledWith({
        name: 'Student Viewer',
        email: 'student@example.com',
        password: 'LongViewerPass123!',
      })
    })
    expect(window.sessionStorage.getItem('accessToken')).toBe('new-viewer-session-token')
  })

  it('signs in with an email and stores the returned session token', async () => {
    const user = userEvent.setup()
    authApi.login.mockResolvedValue({
      access_token: 'admin-session-token',
      user: { id: 1, name: 'Admin', email: 'admin@example.com', role: 'admin' },
    })

    render(
      <AuthProvider>
        <MemoryRouter>
          <AuthPage />
        </MemoryRouter>
      </AuthProvider>
    )

    await user.type(await screen.findByLabelText('Email'), 'admin@example.com')
    await user.type(screen.getByLabelText(/Password/), 'AdminPassword123!')
    await user.click(screen.getByRole('button', { name: 'Sign in' }))

    await waitFor(() => {
      expect(authApi.login).toHaveBeenCalledWith({
        email: 'admin@example.com',
        password: 'AdminPassword123!',
      })
    })
    expect(window.sessionStorage.getItem('accessToken')).toBe('admin-session-token')
  })
})
