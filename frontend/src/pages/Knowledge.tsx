import { FormEvent, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api/client'
import Badge from '../components/Badge'
import Topbar from '../components/Topbar'
import type { KnowledgeAnswer, SearchHit } from '../types'

export default function Knowledge() {
  const [query, setQuery] = useState('')
  const [mode, setMode] = useState<'search' | 'ask'>('ask')
  const [hits, setHits] = useState<SearchHit[]>([])
  const [answer, setAnswer] = useState<KnowledgeAnswer | null>(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const run = async (e: FormEvent) => {
    e.preventDefault()
    if (query.trim().length < 2) return
    setError('')
    setLoading(true)
    setHits([])
    setAnswer(null)
    try {
      if (mode === 'ask') {
        setAnswer(await api.ask(query))
      } else {
        setHits(await api.search(query))
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Request failed')
    } finally {
      setLoading(false)
    }
  }

  return (
    <>
      <Topbar />
      <div className="container" style={{ maxWidth: 760 }}>
        <h1>Knowledge Intelligence</h1>
        <p className="muted">
          Ask questions over organizational memory. Answers are always backed by evidence.
        </p>

        <div className="card">
          <div className="row mb">
            <button
              className={`btn ${mode === 'ask' ? '' : 'secondary'}`}
              onClick={() => setMode('ask')}
            >
              Ask
            </button>
            <button
              className={`btn ${mode === 'search' ? '' : 'secondary'}`}
              onClick={() => setMode('search')}
            >
              Search
            </button>
          </div>
          <form onSubmit={run} className="row">
            <input
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              placeholder={mode === 'ask' ? 'e.g. Why was the release delayed?' : 'e.g. certification firmware'}
              required
            />
            <button className="btn" type="submit" disabled={loading}>
              {loading ? 'Thinking...' : mode === 'ask' ? 'Ask' : 'Search'}
            </button>
          </form>
          {error && <div className="error">{error}</div>}
        </div>

        {answer && (
          <div className="card">
            <h2>Answer</h2>
            <p style={{ whiteSpace: 'pre-wrap' }}>{answer.answer}</p>
            <div className="muted mb">Provider: {answer.provider}</div>
            <h3>Evidence</h3>
            {answer.evidence.map((e, i) => (
              <div key={`${e.kind}-${e.id}-${i}`} className="mb" style={{ borderBottom: '1px solid var(--border)', paddingBottom: 8 }}>
                <div className="row">
                  <Badge text={e.kind} />
                  {e.discussion_id && <Link to={`/discussions/${e.discussion_id}`}>{e.title}</Link>}
                  {!e.discussion_id && <span>{e.title}</span>}
                </div>
                <div className="muted" style={{ marginTop: 4 }}>{e.snippet}</div>
              </div>
            ))}
            {answer.evidence.length === 0 && <div className="muted">No evidence references.</div>}
          </div>
        )}

        {hits.length > 0 && (
          <div className="card">
            <h2>Results ({hits.length})</h2>
            {hits.map((h) => (
              <div key={`${h.kind}-${h.id}`} className="mb" style={{ borderBottom: '1px solid var(--border)', paddingBottom: 8 }}>
                <div className="row">
                  <Badge text={h.kind} />
                  {h.discussion_id && <Link to={`/discussions/${h.discussion_id}`}>{h.title}</Link>}
                  {!h.discussion_id && <span>{h.title}</span>}
                </div>
                <div className="muted" style={{ marginTop: 4 }}>{h.snippet}</div>
              </div>
            ))}
          </div>
        )}
        {!loading && !answer && hits.length === 0 && !error && (
          <div className="card empty">Try a question like &ldquo;Why was the release delayed?&rdquo;</div>
        )}
      </div>
    </>
  )
}
