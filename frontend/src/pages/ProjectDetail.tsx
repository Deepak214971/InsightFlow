import { FormEvent, useCallback, useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api } from '../api/client'
import Badge from '../components/Badge'
import HealthGrid from '../components/HealthGrid'
import Members from '../components/Members'
import Topbar from '../components/Topbar'
import type { Alert, Dashboard, DiscussionSummary } from '../types'

export default function ProjectDetail() {
  const { projectId } = useParams()
  const pid = Number(projectId)
  const [dashboard, setDashboard] = useState<Dashboard | null>(null)
  const [discussions, setDiscussions] = useState<DiscussionSummary[]>([])
  const [alerts, setAlerts] = useState<Alert[]>([])
  const [title, setTitle] = useState('')
  const [body, setBody] = useState('')
  const [tags, setTags] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  const load = useCallback(async () => {
    setLoading(true)
    setError('')
    try {
      const [dash, dis, alertRes] = await Promise.all([
        api.dashboard(pid),
        api.discussions(pid),
        api.alerts(pid),
      ])
      setDashboard(dash)
      setDiscussions(dis)
      setAlerts(alertRes.alerts)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load project')
    } finally {
      setLoading(false)
    }
  }, [pid])

  useEffect(() => {
    void load()
  }, [load])

  const createDiscussion = async (e: FormEvent) => {
    e.preventDefault()
    setError('')
    try {
      const tagList = tags
        .split(',')
        .map((t) => t.trim())
        .filter(Boolean)
      await api.createDiscussion(pid, title, body, tagList)
      setTitle('')
      setBody('')
      setTags('')
      await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create discussion')
    }
  }

  if (loading && !dashboard) {
    return (
      <>
        <Topbar />
        <div className="container">
          <div className="empty">Loading...</div>
        </div>
      </>
    )
  }

  return (
    <>
      <Topbar />
      <div className="container">
        <h1>Project Dashboard</h1>

        <div className="card">
          <h2>Project Health</h2>
          {dashboard && <HealthGrid health={dashboard.health} />}
        </div>

        <div className="card">
          <h2>Action Center</h2>
          {dashboard && dashboard.action_center.length > 0 ? (
            <table>
              <thead>
                <tr>
                  <th>Action</th>
                  <th>Owner</th>
                  <th>Due Date</th>
                  <th>Status</th>
                  <th>Confidence</th>
                </tr>
              </thead>
              <tbody>
                {dashboard.action_center.map((a) => (
                  <tr key={a.id}>
                    <td>{a.summary}</td>
                    <td>{a.owner || '—'}</td>
                    <td>{a.deadline || '—'}</td>
                    <td>
                      <Badge text={a.status} tone={a.status === 'Overdue' ? 'red' : 'green'} />
                    </td>
                    <td>{Math.round(a.confidence * 100)}%</td>
                  </tr>
                ))}
              </tbody>
            </table>
          ) : (
            <div className="empty">No actions yet.</div>
          )}
        </div>

        <div className="card">
          <h2>Decision Log</h2>
          {dashboard && dashboard.decision_log.length > 0 ? (
            <table>
              <thead>
                <tr>
                  <th>Decision</th>
                  <th>Reason</th>
                  <th>Participants</th>
                  <th>Source</th>
                </tr>
              </thead>
              <tbody>
                {dashboard.decision_log.map((d) => (
                  <tr key={d.id}>
                    <td>{d.summary}</td>
                    <td>{d.reason || '—'}</td>
                    <td>{d.participants || '—'}</td>
                    <td>{d.source_discussion}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          ) : (
            <div className="empty">No decisions logged yet.</div>
          )}
        </div>

        <div className="card">
          <h2>Create discussion</h2>
          <form onSubmit={createDiscussion}>
            <label>Title</label>
            <input value={title} onChange={(e) => setTitle(e.target.value)} required />
            <label>Body (team communication to analyze)</label>
            <textarea value={body} onChange={(e) => setBody(e.target.value)} required />
            <label>Tags (comma separated)</label>
            <input value={tags} onChange={(e) => setTags(e.target.value)} placeholder="release, certification" />
            {error && <div className="error">{error}</div>}
            <div className="mt">
              <button className="btn" type="submit">
                Create discussion
              </button>
            </div>
          </form>
        </div>

        {alerts.length > 0 && (
          <div className="card">
            <h2>Proactive Alerts</h2>
            {alerts.map((a) => (
              <div key={a.id} className="mb" style={{ borderBottom: '1px solid var(--border)', paddingBottom: 8 }}>
                <div className="row">
                  <Badge text={a.severity} tone={a.severity === 'critical' ? 'red' : 'yellow'} />
                  <strong>{a.title}</strong>
                </div>
                <div className="muted" style={{ marginTop: 4 }}>{a.message}</div>
              </div>
            ))}
          </div>
        )}

        <h2>Discussions</h2>
        {discussions.length === 0 ? (
          <div className="empty">No discussions yet.</div>
        ) : (
          discussions.map((d) => (
            <Link key={d.id} to={`/discussions/${d.id}`} className="list-link">
              <div className="space-between row">
                <div>
                  <div className="title">{d.title}</div>
                  <div className="muted">
                    {d.body.slice(0, 120)}
                    {d.body.length > 120 ? '...' : ''}
                  </div>
                  <div className="row" style={{ gap: 6, marginTop: 6 }}>
                    {d.tags.map((t) => (
                      <Badge key={t} text={t} tone="green" />
                    ))}
                  </div>
                </div>
                <div className="muted">
                  {d.item_count} intelligence items · {d.comment_count} comments
                </div>
              </div>
            </Link>
          ))
        )}

        <Members projectId={pid} />
      </div>
    </>
  )
}
