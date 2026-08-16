import { Navigate, Route, Routes } from 'react-router-dom'
import { getUser } from './api/client'
import AuditLog from './pages/AuditLog'
import DiscussionDetail from './pages/DiscussionDetail'
import GithubIssues from './pages/GithubIssues'
import Knowledge from './pages/Knowledge'
import Landing from './pages/Landing'
import Login from './pages/Login'
import ProjectDetail from './pages/ProjectDetail'
import Projects from './pages/Projects'
import Status from './pages/Status'

function RequireAuth({ children }: { children: React.ReactNode }) {
  return getUser() ? <>{children}</> : <Navigate to="/login" replace />
}

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Landing />} />
      <Route path="/login" element={<Login />} />
      <Route
        path="/projects"
        element={
          <RequireAuth>
            <Projects />
          </RequireAuth>
        }
      />
      <Route
        path="/projects/:projectId"
        element={
          <RequireAuth>
            <ProjectDetail />
          </RequireAuth>
        }
      />
      <Route
        path="/discussions/:discussionId"
        element={
          <RequireAuth>
            <DiscussionDetail />
          </RequireAuth>
        }
      />
      <Route
        path="/github"
        element={
          <RequireAuth>
            <GithubIssues />
          </RequireAuth>
        }
      />
      <Route
        path="/knowledge"
        element={
          <RequireAuth>
            <Knowledge />
          </RequireAuth>
        }
      />
      <Route
        path="/audit"
        element={
          <RequireAuth>
            <AuditLog />
          </RequireAuth>
        }
      />
      <Route
        path="/status"
        element={
          <RequireAuth>
            <Status />
          </RequireAuth>
        }
      />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
