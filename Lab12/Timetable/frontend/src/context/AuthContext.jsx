import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { authApi } from '../services/api'

const AuthContext = createContext(null)

function saveSession(session) {
  window.sessionStorage.setItem('accessToken', session.access_token)
  return session.user
}

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)

  const clearSession = useCallback(() => {
    window.sessionStorage.removeItem('accessToken')
    setUser(null)
  }, [])

  useEffect(() => {
    if (!window.sessionStorage.getItem('accessToken')) {
      setLoading(false)
      return
    }

    authApi
      .me()
      .then(setUser)
      .catch(clearSession)
      .finally(() => setLoading(false))
  }, [clearSession])

  const signIn = useCallback(async (credentials) => {
    const account = saveSession(await authApi.login(credentials))
    setUser(account)
    return account
  }, [])

  const signUp = useCallback(async (credentials) => {
    const account = saveSession(await authApi.signup(credentials))
    setUser(account)
    return account
  }, [])

  const signOut = useCallback(async () => {
    try {
      await authApi.logout()
    } finally {
      clearSession()
    }
  }, [clearSession])

  const value = useMemo(
    () => ({ user, loading, isAdmin: user?.role === 'admin', signIn, signUp, signOut }),
    [user, loading, signIn, signUp, signOut]
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (!context) throw new Error('useAuth must be used within AuthProvider.')
  return context
}
