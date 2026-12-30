import React from 'react'
import { describe, it, expect, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { ToastProvider } from '../context/ToastContext'
import AIAssistant from '../pages/AIAssistant'
import { PageHeader, StatCard, Badge } from '../components/UI'

vi.mock('../services/api', () => ({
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
})
