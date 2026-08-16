import { useEffect, useState } from 'react'
import { api } from '../api/client'
import Badge from '../components/Badge'
import Topbar from '../components/Topbar'
import type { SystemStatus } from '../types'

export default function Status() {
  const [status, setStatus] = useState<SystemStatus | null>(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    Promise.all([api.healthLive(), api.healthReady(), api.metrics()])
      .then(([live, ready, metrics]) => {
        setStatus({ live, ready, metrics })
        setLoading(false)
      })
      .catch((err) => {
        setError(err instanceof Error ? err.message : 'Failed to load status')
        setLoading(false)
      })
  }, [])

  const summary = (list: string): Record<string, number> => {
    const out: Record<string, number> = {}
    for (const line of list.split('\n')) {
      if (line.includes('_total')) {
        const [name, value] = line.split(' ')
        const clean = name.split('{')[0]
        if (!out[clean]) out[clean] = 0
        const num = parseFloat(value)
        if (!Number.isNaN(num)) out[clean] += num
      }
    }
    return out
  }

  const totals = status ? summary(status.metrics) : {}

  return (
    <>
      <Topbar />
      <div className="container">
        <h1>System Status</h1>
        <p className="muted">
          Phase 9 observability: liveness, readiness, and operational metrics.
        </p>
        {error && <div className="error">{error}</div>}
        {loading && <div className="empty">Loading...</div>}
        {status && (
          <>
            <div className="row" style={{ gap: 12, marginBottom: 16 }}>
              <div className="card" style={{ flex: 1 }}>
                <h2>Liveness</h2>
                <Badge
                  text={status.live.status}
                  tone={status.live.status === 'alive' ? 'green' : 'red'}
                />
              </div>
              <div className="card" style={{ flex: 1 }}>
                <h2>Readiness</h2>
                <Badge
                  text={`${status.ready.status} · DB ${status.ready.database ?? '?'}`}
                  tone={status.ready.status === 'ready' ? 'green' : 'red'}
                />
              </div>
            </div>

            <div className="card">
              <h2>Request Metrics</h2>
              {Object.keys(totals).length === 0 ? (
                <div className="empty">No traffic recorded yet.</div>
              ) : (
                <table>
                  <thead>
                    <tr>
                      <th>Metric</th>
                      <th>Count</th>
                    </tr>
                  </thead>
                  <tbody>
                    {Object.entries(totals)
                      .sort((a, b) => b[1] - a[1])
                      .map(([name, value]) => (
                        <tr key={name}>
                          <td className="mono">{name}</td>
                          <td>{value}</td>
                        </tr>
                      ))}
                  </tbody>
                </table>
              )}
            </div>

            <details className="card">
              <summary className="title">Raw metrics (Prometheus format)</summary>
              <pre className="mono" style={{ whiteSpace: 'pre-wrap', fontSize: 12 }}>
                {status.metrics}
              </pre>
            </details>
          </>
        )}
      </div>
    </>
  )
}
