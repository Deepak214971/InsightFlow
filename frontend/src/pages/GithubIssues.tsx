import { useEffect, useState } from 'react'
import { api } from '../api/client'
import Badge from '../components/Badge'
import Topbar from '../components/Topbar'
import type { GithubIssue } from '../types'

export default function GithubIssues() {
  const [issues, setIssues] = useState<GithubIssue[]>([])
  const [error, setError] = useState('')

  useEffect(() => {
    api
      .githubIssues()
      .then(setIssues)
      .catch((err) => setError(err instanceof Error ? err.message : 'Failed to load issues'))
  }, [])

  return (
    <>
      <Topbar />
      <div className="container">
        <h1>GitHub Intelligence</h1>
        <p className="muted">
          Phase 4 foundation: linked issues surface as potential risks with suggested owners.
        </p>
        {error && <div className="error">{error}</div>}
        {issues.map((issue) => (
          <div className="card" key={issue.id}>
            <div className="space-between row">
              <div>
                <div>
                  <strong>{issue.number}</strong> {issue.title}
                </div>
                <div className="muted">
                  Age: {issue.age_days} days · Suggested owner: {issue.suggested_owner}
                </div>
              </div>
              <Badge text={issue.risk_level} tone={issue.risk_level === 'high' ? 'red' : issue.risk_level === 'medium' ? 'yellow' : 'green'} />
            </div>
          </div>
        ))}
      </div>
    </>
  )
}
