import React, { useState } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { CalendarDays, LockKeyhole, ShieldCheck } from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { extractErrorMessage } from '../services/api'

export default function AuthPage({ signup = false }) {
  const { user, loading, signIn, signUp } = useAuth()
  const navigate = useNavigate()
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  if (loading) return null
  if (user) return <Navigate to="/" replace />

  const submit = async (event) => {
    event.preventDefault()
    setError('')
    setBusy(true)
    try {
      if (signup) await signUp({ name, email, password })
      else await signIn({ email, password })
      navigate('/', { replace: true })
    } catch (requestError) {
      setError(extractErrorMessage(requestError))
    } finally {
      setBusy(false)
    }
  }

  return (
    <main className="min-h-screen flex items-center justify-center bg-slate-950 px-4 py-10">
      <div className="w-full max-w-md">
        <div className="mb-7 text-center">
          <div className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-brand-600 shadow-lg">
            <CalendarDays className="h-7 w-7 text-white" />
          </div>
          <h1 className="text-2xl font-bold text-white">SmartTimetable</h1>
          <p className="mt-1 text-sm text-slate-400">University scheduling, made simpler</p>
        </div>

        <section className="rounded-2xl border border-slate-200 bg-white p-7 shadow-xl">
          <div className="mb-6 flex items-start gap-3">
            <div className="rounded-xl bg-brand-50 p-2 text-brand-700">
              {signup ? <ShieldCheck className="h-5 w-5" /> : <LockKeyhole className="h-5 w-5" />}
            </div>
            <div>
              <h2 className="text-lg font-semibold text-slate-900">
                {signup ? 'Create a viewer account' : 'Welcome back'}
              </h2>
              <p className="mt-1 text-sm text-slate-500">
                {signup
                  ? 'Students and teachers can sign up to view timetables.'
                  : 'Sign in to view your university timetable.'}
              </p>
            </div>
          </div>

          <form onSubmit={submit} className="space-y-4">
            {signup && (
              <label className="block">
                <span className="label-text">Name</span>
                <input
                  autoComplete="name"
                  className="input-field"
                  maxLength={120}
                  minLength={2}
                  onChange={(event) => setName(event.target.value)}
                  required
                  value={name}
                />
              </label>
            )}
            <label className="block">
              <span className="label-text">Email</span>
              <input
                autoComplete="email"
                className="input-field"
                onChange={(event) => setEmail(event.target.value)}
                required
                type="email"
                value={email}
              />
            </label>
            <label className="block">
              <span className="label-text">Password</span>
              <input
                autoComplete={signup ? 'new-password' : 'current-password'}
                className="input-field"
                maxLength={128}
                minLength={signup ? 12 : 1}
                onChange={(event) => setPassword(event.target.value)}
                required
                type="password"
                value={password}
              />
              {signup && (
                <span className="mt-1 block text-xs text-slate-500">Use at least 12 characters.</span>
              )}
            </label>

            {error && (
              <div role="alert" className="rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700">
                {error}
              </div>
            )}

            <button type="submit" className="btn-primary w-full py-2.5" disabled={busy}>
              {busy ? 'Please wait…' : signup ? 'Create viewer account' : 'Sign in'}
            </button>
          </form>

          <p className="mt-5 text-center text-sm text-slate-600">
            {signup ? 'Already have an account?' : 'New student or teacher?'}{' '}
            <Link
              className="font-semibold text-brand-700 hover:text-brand-800"
              to={signup ? '/login' : '/signup'}
            >
              {signup ? 'Sign in' : 'Sign up'}
            </Link>
          </p>
        </section>
        <p className="mt-5 text-center text-xs text-slate-500">
          Administrators are provisioned by the system owner; public sign-up is viewer-only.
        </p>
      </div>
    </main>
  )
}
