import { useEffect, useState } from 'react'
import { api } from '../api/client'
import Topbar from '../components/Topbar'
import type { AuditLogEntry } from '../types'

export default function AuditLog() {
  const [logs, setLogs] = useState<AuditLogEntry[]>([])
  const [error, setError] = useState('')

  useEffect(() => {
    api
      .auditLogs()
      .then(setLogs)
      .catch((err) => setError(err instanceof Error ? err.message : 'Failed to load logs'))
  }, [])

  return (
    <>
      <Topbar />
      <div className="container">
        <h1>Audit Log</h1>
        <p className="muted">
          Every mutation is recorded for traceability (Phase 9 production readiness).
        </p>
        {error && <div className="error">{error}</div>}
        {logs.length === 0 ? (
          <div className="empty">No audit events yet.</div>
        ) : (
          <div className="card">
            <table>
              <thead>
                <tr>
                  <th>Time</th>
                  <th>Action</th>
                  <th>Resource</th>
                  <th>Detail</th>
                  <th>Request ID</th>
                </tr>
              </thead>
              <tbody>
                {logs.map((l) => (
                  <tr key={l.id}>
                    <td className="muted">{new Date(l.created_at).toLocaleString()}</td>
                    <td>{l.action}</td>
                    <td>
                      {l.resource_type}
                      {l.resource_id && <span className="muted"> #{l.resource_id}</span>}
                    </td>
                    <td className="muted">{l.detail}</td>
                    <td className="muted">{l.request_id}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </>
  )
}
