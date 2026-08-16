import { FormEvent, useCallback, useEffect, useState } from 'react'
import { api } from '../api/client'
import Badge from './Badge'
import type { ProjectMember } from '../types'

const ROLE_TONE: Record<string, 'green' | 'yellow' | 'red'> = {
  owner: 'red',
  admin: 'yellow',
  member: 'green',
}

export default function Members({ projectId }: { projectId: number }) {
  const [members, setMembers] = useState<ProjectMember[]>([])
  const [email, setEmail] = useState('')
  const [role, setRole] = useState('member')
  const [error, setError] = useState('')

  const load = useCallback(async () => {
    setError('')
    try {
      setMembers(await api.projectMembers(projectId))
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load members')
    }
  }, [projectId])

  useEffect(() => {
    void load()
  }, [load])

  const add = async (e: FormEvent) => {
    e.preventDefault()
    setError('')
    try {
      await api.addMember(projectId, email, role)
      setEmail('')
      await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to add member')
    }
  }

  const changeRole = async (m: ProjectMember, next: string) => {
    try {
      await api.changeMemberRole(projectId, m.user_id, next)
      await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to change role')
    }
  }

  const remove = async (m: ProjectMember) => {
    if (!window.confirm(`Remove ${m.email} from the project?`)) return
    setError('')
    try {
      await api.removeMember(projectId, m.user_id)
      await load()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to remove member')
    }
  }

  return (
    <div className="card">
      <h2>Members</h2>
      <form onSubmit={add} className="row" style={{ marginBottom: 12 }}>
        <input
          type="email"
          value={email}
          onChange={(e) => setEmail(e.target.value)}
          placeholder="member@example.com"
          required
        />
        <select value={role} onChange={(e) => setRole(e.target.value)}>
          <option value="member">Member</option>
          <option value="admin">Admin</option>
        </select>
        <button className="btn" type="submit">
          Add
        </button>
      </form>
      {error && <div className="error">{error}</div>}
      <table>
        <thead>
          <tr>
            <th>User</th>
            <th>Role</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody>
          {members.map((m) => (
            <tr key={m.user_id}>
              <td>
                {m.full_name || m.email}
                <div className="muted">{m.email}</div>
              </td>
              <td>
                <Badge text={m.role} tone={ROLE_TONE[m.role]} />
              </td>
              <td>
                {m.role !== 'owner' && (
                  <div className="row" style={{ gap: 6 }}>
                    <select
                      value={m.role}
                      onChange={(e) => void changeRole(m, e.target.value)}
                    >
                      <option value="member">Member</option>
                      <option value="admin">Admin</option>
                    </select>
                    <button className="btn danger" onClick={() => void remove(m)}>
                      Remove
                    </button>
                  </div>
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
