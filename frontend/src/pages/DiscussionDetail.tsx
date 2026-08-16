import { useCallback, useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api } from '../api/client'
import Badge from '../components/Badge'
import Topbar from '../components/Topbar'
import type { Discussion, IntelligenceItem } from '../types'

const SAMPLE = `We can't complete certification until the new firmware arrives. Rahul will coordinate with Samsung and get it by Friday. Amit is automating the test harness to be ready by Aug 16. If firmware slips past Friday, the Aug 20 release is at risk.`

export default function DiscussionDetail() {
  const { discussionId } = useParams()
  const did = Number(discussionId)
  const [discussion, setDiscussion] = useState<Discussion | null>(null)
  const [error, setError] = useState('')
  const [analyzing, setAnalyzing] = useState(false)
  const [comment, setComment] = useState('')

  const load = useCallback(async () => {
    setError('')
    try {
      setDiscussion(await api.discussion(did))
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load discussion')
    }
  }, [did])

  useEffect(() => {
    void load()
  }, [load])

  const analyze = async () => {
    setAnalyzing(true)
    setError('')
    try {
      await api.analyze(did)
      await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Analysis failed')
    } finally {
      setAnalyzing(false)
    }
  }

  const confirm = async (item: IntelligenceItem, status: 'confirmed' | 'rejected') => {
    await api.confirm(item.id, status)
    await load()
  }

  const addComment = async () => {
    if (!comment.trim()) return
    await api.addComment(did, comment)
    setComment('')
    await load()
  }

  return (
    <>
      <Topbar />
      <div className="container">
        <Link to="/projects" className="muted">
          &larr; Back
        </Link>
        {error && <div className="error">{error}</div>}
        {discussion && (
          <>
            <h1>{discussion.title}</h1>
            <div className="card">
              <div className="row space-between">
                <div className="muted">Source: {discussion.source}</div>
                <div className="row">
                  {discussion.tags.map((t) => (
                    <Badge key={t} text={t} tone="green" />
                  ))}
                </div>
              </div>
              <p style={{ whiteSpace: 'pre-wrap' }}>{discussion.body}</p>
            </div>

            <div className="card">
              <h2>Comments ({discussion.comments.length})</h2>
              {discussion.comments.map((c) => (
                <div key={c.id} className="mb" style={{ borderBottom: '1px solid var(--border)', paddingBottom: 8 }}>
                  <div>
                    <strong>{c.author_name}</strong>{' '}
                    <span className="muted">· {new Date(c.created_at).toLocaleString()}</span>
                  </div>
                  <div style={{ marginTop: 4 }}>{c.body}</div>
                </div>
              ))}
              {discussion.comments.length === 0 && <div className="muted">No comments yet.</div>}
              <div className="row mt">
                <textarea
                  style={{ minHeight: 60 }}
                  value={comment}
                  onChange={(e) => setComment(e.target.value)}
                  placeholder="Add a comment..."
                />
                <button className="btn" onClick={() => void addComment()} disabled={!comment.trim()}>
                  Comment
                </button>
              </div>
            </div>

            <div className="row space-between mb">
              <h2 style={{ margin: 0 }}>AI Analysis</h2>
              <button className="btn" onClick={analyze} disabled={analyzing}>
                {analyzing ? 'Analyzing...' : 'Run AI analysis'}
              </button>
            </div>

            {discussion.intelligence.length === 0 ? (
              <div className="card empty">
                No intelligence extracted yet. Run the analysis to detect actions, decisions, risks,
                dependencies, and questions.
                <p className="muted">Example input:</p>
                <p className="muted" style={{ fontStyle: 'italic' }}>
                  {SAMPLE}
                </p>
              </div>
            ) : (
              discussion.intelligence.map((item) => (
                <div className="card" key={item.id}>
                  <div className="space-between row">
                    <Badge kind={item.item_type} />
                    <span className="muted">provider: {item.provider}</span>
                  </div>
                  <h3>{item.summary}</h3>
                  <div className="row" style={{ flexWrap: 'wrap', gap: 16 }}>
                    {item.owner && <span className="muted">Owner: <strong>{item.owner}</strong></span>}
                    {item.deadline && <span className="muted">Due: <strong>{item.deadline}</strong></span>}
                    {item.participants && <span className="muted">Participants: {item.participants}</span>}
                  </div>
                  {item.reason && <div className="muted">Reason: {item.reason}</div>}
                  {item.source_message && (
                    <div className="muted" style={{ marginTop: 8 }}>
                      Source: &ldquo;{item.source_message}&rdquo;
                    </div>
                  )}
                  <div className="row space-between mt">
                    <div>
                      <div className="muted">Confidence: {Math.round(item.confidence * 100)}%</div>
                      <div className="conf-bar" style={{ width: 140 }}>
                        <div style={{ width: `${item.confidence * 100}%` }} />
                      </div>
                    </div>
                    <div className="row">
                      <Badge text={item.status} tone={item.status === 'confirmed' ? 'green' : item.status === 'draft' ? 'yellow' : 'red'} />
                      {item.status === 'draft' && (
                        <>
                          <button className="btn secondary" onClick={() => void confirm(item, 'confirmed')}>
                            Confirm
                          </button>
                          <button className="btn danger" onClick={() => void confirm(item, 'rejected')}>
                            Reject
                          </button>
                        </>
                      )}
                    </div>
                  </div>
                </div>
              ))
            )}
          </>
        )}
      </div>
    </>
  )
}
