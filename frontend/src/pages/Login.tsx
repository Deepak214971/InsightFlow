import { FormEvent, useEffect, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { api, setSession } from '../api/client'

const REDIRECT_URI = `${window.location.origin}/login`
const PENDING_PROVIDER_KEY = 'insightflow_oauth_provider'

type OAuthProvider = 'github' | 'google'

export default function Login() {
  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [fullName, setFullName] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)
  const [oauthEnabled, setOauthEnabled] = useState<Record<OAuthProvider, boolean>>({
    github: false,
    google: false,
  })
  const [searchParams] = useSearchParams()
  const navigate = useNavigate()

  useEffect(() => {
    const code = searchParams.get('code')
    const state = searchParams.get('state')
    const pendingProvider = sessionStorage.getItem(PENDING_PROVIDER_KEY) as OAuthProvider | null
    if (code && state && pendingProvider) {
      sessionStorage.removeItem(PENDING_PROVIDER_KEY)
      setLoading(true)
      const call =
        pendingProvider === 'google'
          ? api.oauthGoogleCallback(code, state, REDIRECT_URI)
          : api.oauthGitHubCallback(code, state, REDIRECT_URI)
      call
        .then((res) => {
          setSession(res.access_token, res.user)
          navigate('/projects')
        })
        .catch((err) => {
          setError(err instanceof Error ? err.message : 'OAuth failed')
          setLoading(false)
        })
      return
    }
    api
      .oauthGitHubUrl(REDIRECT_URI)
      .then(() => setOauthEnabled((p) => ({ ...p, github: true })))
      .catch(() => setOauthEnabled((p) => ({ ...p, github: false })))
    api
      .oauthGoogleUrl(REDIRECT_URI)
      .then(() => setOauthEnabled((p) => ({ ...p, google: true })))
      .catch(() => setOauthEnabled((p) => ({ ...p, google: false })))
  }, [searchParams, navigate])

  const oauthLogin = async (provider: OAuthProvider) => {
    setError('')
    try {
      sessionStorage.setItem(PENDING_PROVIDER_KEY, provider)
      const res =
        provider === 'google'
          ? await api.oauthGoogleUrl(REDIRECT_URI)
          : await api.oauthGitHubUrl(REDIRECT_URI)
      window.location.href = res.authorize_url
    } catch (err) {
      sessionStorage.removeItem(PENDING_PROVIDER_KEY)
      setError(err instanceof Error ? err.message : 'OAuth unavailable')
    }
  }

  const submit = async (e: FormEvent) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      const res =
        mode === 'login'
          ? await api.login(email, password)
          : await api.register(email, password, fullName)
      setSession(res.access_token, res.user)
      navigate('/projects')
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Request failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="container" style={{ maxWidth: 420 }}>
      <h1 style={{ color: 'var(--accent)' }}>InsightFlow</h1>
      <p className="muted">
        Turn unstructured team communication into decisions, actions, risks, and dependencies.
      </p>
      <div className="card" style={{ marginTop: 24 }}>
        <h2>{mode === 'login' ? 'Sign in' : 'Create account'}</h2>
        <form onSubmit={submit}>
          {mode === 'register' && (
            <>
              <label>Full name</label>
              <input value={fullName} onChange={(e) => setFullName(e.target.value)} />
            </>
          )}
          <label>Email</label>
          <input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />
          <label>Password</label>
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
            minLength={8}
          />
          {error && <div className="error">{error}</div>}
          <div className="mt">
            <button className="btn" type="submit" disabled={loading}>
              {loading ? 'Please wait...' : mode === 'login' ? 'Sign in' : 'Register'}
            </button>
          </div>
          {mode === 'login' && (oauthEnabled.github || oauthEnabled.google) && (
            <div className="oauth-divider">
              <span>or continue with</span>
            </div>
          )}
          {mode === 'login' && (
            <div className="oauth-buttons">
              {oauthEnabled.google && (
                <button
                  className="btn oauth-btn"
                  type="button"
                  onClick={() => void oauthLogin('google')}
                  disabled={loading}
                >
                  <span className="oauth-icon">G</span> Google
                </button>
              )}
              {oauthEnabled.github && (
                <button
                  className="btn oauth-btn"
                  type="button"
                  onClick={() => void oauthLogin('github')}
                  disabled={loading}
                >
                  <span className="oauth-icon">GH</span> GitHub
                </button>
              )}
            </div>
          )}
        </form>
        <p className="mt muted">
          {mode === 'login' ? 'No account yet?' : 'Already registered?'}{' '}
          <a
            href="#"
            onClick={(e) => {
              e.preventDefault()
              setMode(mode === 'login' ? 'register' : 'login')
              setError('')
            }}
          >
            {mode === 'login' ? 'Register' : 'Sign in'}
          </a>
        </p>
        {mode === 'login' && (
          <div className="card" style={{ background: 'var(--bg-soft)', marginTop: 12 }}>
            <strong>Demo account</strong>
            <div className="muted">demo@intelligence.app / demo1234</div>
          </div>
        )}
      </div>
    </div>
  )
}
