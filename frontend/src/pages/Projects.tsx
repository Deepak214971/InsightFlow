import { FormEvent, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api/client'
import Topbar from '../components/Topbar'
import type { Project } from '../types'

export default function Projects() {
  const [projects, setProjects] = useState<Project[]>([])
  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  const load = async () => {
    setLoading(true)
    try {
      setProjects(await api.projects())
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load projects')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    void load()
  }, [])

  const create = async (e: FormEvent) => {
    e.preventDefault()
    setError('')
    try {
      await api.createProject(name, description)
      setName('')
      setDescription('')
      await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create project')
    }
  }

  return (
    <>
      <Topbar />
      <div className="container">
        <div className="card">
          <h2>Create project</h2>
          <form onSubmit={create}>
            <label>Project name</label>
            <input value={name} onChange={(e) => setName(e.target.value)} required />
            <label>Description</label>
            <textarea value={description} onChange={(e) => setDescription(e.target.value)} />
            {error && <div className="error">{error}</div>}
            <div className="mt">
              <button className="btn" type="submit">
                Create project
              </button>
            </div>
          </form>
        </div>

        <h2>Your projects</h2>
        {loading ? (
          <div className="empty">Loading...</div>
        ) : projects.length === 0 ? (
          <div className="empty">No projects yet. Create one above.</div>
        ) : (
          projects.map((p) => (
            <Link key={p.id} to={`/projects/${p.id}`} className="list-link">
              <div className="space-between row">
                <div>
                  <div className="title">{p.name}</div>
                  <div className="muted">{p.description}</div>
                </div>
                <div className="muted">
                  {p.discussion_count} discussions · {p.intelligence_count} intelligence items
                </div>
              </div>
            </Link>
          ))
        )}
      </div>
    </>
  )
}
