import { getUser } from '../api/client'
import { clearSession } from '../api/client'
import { Link, useNavigate } from 'react-router-dom'

export default function Topbar() {
  const user = getUser()
  const navigate = useNavigate()

  const logout = () => {
    clearSession()
    navigate('/login')
  }

  return (
    <div className="topbar">
      <div className="brand">
        <Link to="/projects">InsightFlow</Link>
      </div>
      <nav>
        <Link to="/projects">Projects</Link>
        <Link to="/github">GitHub</Link>
        <Link to="/knowledge">Knowledge</Link>
        <Link to="/audit">Audit</Link>
        <Link to="/status">Status</Link>
        {user && <span className="muted">{user.full_name || user.email}</span>}
        <button className="btn secondary" onClick={logout}>
          Logout
        </button>
      </nav>
    </div>
  )
}
