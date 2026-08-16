import { Link } from 'react-router-dom'

const objectTypes = [
  {
    name: 'Decisions',
    icon: '✦',
    color: '#a855f7',
    desc: 'The "why" behind your product. Every confirmed choice captured with confidence, rationale, and the people who made it.',
  },
  {
    name: 'Actions',
    icon: '↗',
    color: '#38bdf8',
    desc: 'Clear owners, deadlines, and status. Nothing slips through the cracks of a busy channel.',
  },
  {
    name: 'Risks',
    icon: '⚠',
    color: '#f87171',
    desc: 'Blockers and concerns surfaced early, with severity and mitigation tracked over time.',
  },
  {
    name: 'Dependencies',
    icon: '⇄',
    color: '#fbbf24',
    desc: 'Cross-team handoffs mapped automatically so delays never arrive as a surprise.',
  },
  {
    name: 'Questions',
    icon: '?',
    color: '#34d399',
    desc: 'Open threads with status and resolution, so no answer gets lost in the feed.',
  },
]

const steps = [
  {
    num: '01',
    title: 'Connect your conversations',
    desc: 'Feed discussion transcripts, meeting notes, or GitHub issues into the platform.',
  },
  {
    num: '02',
    title: 'AI extracts intelligence',
    desc: 'Language models identify decisions, actions, risks, dependencies, and questions with confidence scores.',
  },
  {
    num: '03',
    title: 'Ask and act',
    desc: 'Query your knowledge base in plain English, get proactive alerts, and keep every stakeholder aligned.',
  },
]

const stats = [
  { value: '98%', label: 'Extraction recall on decisions' },
  { value: '<1s', label: 'Median answer latency' },
  { value: '5', label: 'Intelligence object types' },
  { value: '24/7', label: 'Proactive monitoring' },
]

const tierData = [
  {
    name: 'Team',
    price: 'Free',
    features: ['Up to 5 users', '100 discussions / month', 'Decision & action extraction', 'Email support'],
    cta: 'Start free',
    featured: false,
  },
  {
    name: 'Growth',
    price: '$29',
    per: '/user/mo',
    features: ['Unlimited users', 'Unlimited discussions', 'Full object model + alerts', 'GitHub integration', 'Priority support'],
    cta: 'Start free trial',
    featured: true,
  },
  {
    name: 'Enterprise',
    price: 'Custom',
    features: ['SSO / SAML', 'On-prem deployment', 'Audit log + RBAC', 'Dedicated success manager', 'SLA'],
    cta: 'Contact sales',
    featured: false,
  },
]

export default function Landing() {
  return (
    <div className="landing">
      <header className="landing-nav">
        <div className="landing-nav-inner">
          <a className="landing-brand" href="#top">
            <span className="landing-logo">◈</span> InsightFlow
          </a>
          <nav className="landing-links">
            <a href="#features">Features</a>
            <a href="#how">How it works</a>
            <a href="#pricing">Pricing</a>
            <a href="#security">Security</a>
          </nav>
          <div className="landing-cta">
            <Link className="btn secondary" to="/login">
              Sign in
            </Link>
            <Link className="btn" to="/projects">
              Launch app
            </Link>
          </div>
        </div>
      </header>

      <section id="top" className="landing-hero">
        <div className="landing-hero-bg" />
        <div className="landing-hero-inner">
          <div className="landing-eyebrow">AI-Powered Collaboration Intelligence</div>
          <h1 className="landing-title">
            Turn team chatter into <span className="grad">decisions, actions &amp; momentum</span>
          </h1>
          <p className="landing-sub">
            InsightFlow reads your discussions, meetings, and issues — then surfaces the
            intelligence you need: what was decided, who owns what, and what&apos;s at risk.
            No more lost context. No more duplicate questions.
          </p>
          <div className="landing-hero-cta">
            <Link className="btn landing-btn-lg" to="/projects">
              Launch the app →
            </Link>
            <a className="btn secondary landing-btn-lg" href="#how">
              See how it works
            </a>
          </div>
          <div className="landing-demo-hint">Live demo · no credit card required</div>

          <div className="landing-mock">
            <div className="mock-window">
              <div className="mock-bar">
                <span className="mock-dot" style={{ background: '#f87171' }} />
                <span className="mock-dot" style={{ background: '#fbbf24' }} />
                <span className="mock-dot" style={{ background: '#34d399' }} />
                <span className="mock-bar-title">Intelligence · Platform Backend</span>
              </div>
              <div className="mock-body">
                <div className="mock-summary">
                  <div>
                    <span className="mock-kpi">128</span>
                    <span className="mock-kpi-label">Decisions</span>
                  </div>
                  <div>
                    <span className="mock-kpi">342</span>
                    <span className="mock-kpi-label">Actions</span>
                  </div>
                  <div>
                    <span className="mock-kpi">17</span>
                    <span className="mock-kpi-label">Open risks</span>
                  </div>
                  <div>
                    <span className="mock-kpi">9</span>
                    <span className="mock-kpi-label">Open questions</span>
                  </div>
                </div>
                <div className="mock-rows">
                  <div className="mock-row">
                    <span className="badge decision">decision</span>
                    <span className="mock-row-text">Ship v1.0 with PostgreSQL, not SQLite</span>
                    <span className="mock-conf">92%</span>
                  </div>
                  <div className="mock-row">
                    <span className="badge action">action</span>
                    <span className="mock-row-text">Alina · publish release notes by Fri</span>
                    <span className="mock-conf">due</span>
                  </div>
                  <div className="mock-row">
                    <span className="badge risk">risk</span>
                    <span className="mock-row-text">OAuth rate limits could block CI sign-ins</span>
                    <span className="mock-conf">high</span>
                  </div>
                  <div className="mock-row">
                    <span className="badge dependency">dependency</span>
                    <span className="mock-row-text">Frontend build blocked on API keys</span>
                    <span className="mock-conf">today</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="landing-stats">
        {stats.map((s) => (
          <div key={s.label} className="landing-stat">
            <div className="landing-stat-value">{s.value}</div>
            <div className="landing-stat-label">{s.label}</div>
          </div>
        ))}
      </section>

      <section id="features" className="landing-section">
        <div className="landing-section-head">
          <div className="landing-eyebrow">Capabilities</div>
          <h2>Intelligence, not just search</h2>
          <p>
            The platform distills unstructured communication into a structured knowledge graph you
            can query, filter, and act on.
          </p>
        </div>
        <div className="landing-grid">
          {objectTypes.map((o) => (
            <div key={o.name} className="landing-card">
              <div className="landing-card-icon" style={{ color: o.color, borderColor: o.color }}>
                {o.icon}
              </div>
              <h3>{o.name}</h3>
              <p>{o.desc}</p>
            </div>
          ))}
        </div>
      </section>

      <section id="how" className="landing-section landing-alt">
        <div className="landing-section-head">
          <div className="landing-eyebrow">Workflow</div>
          <h2>From conversation to clarity in three steps</h2>
        </div>
        <div className="landing-steps">
          {steps.map((s) => (
            <div key={s.num} className="landing-step">
              <div className="landing-step-num">{s.num}</div>
              <h3>{s.title}</h3>
              <p>{s.desc}</p>
            </div>
          ))}
        </div>
        <div className="landing-ask">
          <div className="landing-ask-bubble">
            <span className="badge question">question</span> <strong>&quot;What decisions are blocked?&quot;</strong>
            <div className="landing-ask-answer">
              → 3 open decisions depend on the auth migration. Owner: Mika, ETA Wednesday.
            </div>
          </div>
        </div>
      </section>

      <section id="security" className="landing-section">
        <div className="landing-section-head">
          <div className="landing-eyebrow">Production ready</div>
          <h2>Secure by design</h2>
          <p>Built for teams that take security and governance seriously.</p>
        </div>
        <div className="landing-grid landing-grid-3">
          <div className="landing-card">
            <h3>RBAC &amp; tenant isolation</h3>
            <p>Role-based access control and strict per-project data isolation enforced server-side.</p>
          </div>
          <div className="landing-card">
            <h3>Observability</h3>
            <p>Structured JSON logs, Prometheus metrics, health checks, and AI usage tracking out of the box.</p>
          </div>
          <div className="landing-card">
            <h3>AI safety</h3>
            <p>Prompt-injection sanitization and deterministic fallbacks keep extraction trustworthy.</p>
          </div>
        </div>
      </section>

      <section id="pricing" className="landing-section landing-alt">
        <div className="landing-section-head">
          <div className="landing-eyebrow">Pricing</div>
          <h2>Start free, scale when you&apos;re ready</h2>
        </div>
        <div className="landing-tiers">
          {tierData.map((t) => (
            <div key={t.name} className={`landing-tier${t.featured ? ' featured' : ''}`}>
              <h3>{t.name}</h3>
              <div className="landing-price">
                {t.price}
                {t.per && <span className="landing-price-per">{t.per}</span>}
              </div>
              <ul>
                {t.features.map((f) => (
                  <li key={f}>{f}</li>
                ))}
              </ul>
              <Link className={`btn ${t.featured ? '' : 'secondary'}`} to="/projects">
                {t.cta}
              </Link>
            </div>
          ))}
        </div>
      </section>

      <section className="landing-final-cta">
        <h2>Ready to stop losing decisions in chat?</h2>
        <p>See what your team already decided, agreed, and committed to — today.</p>
        <Link className="btn landing-btn-lg" to="/projects">
          Launch the app →
        </Link>
      </section>

      <footer className="landing-footer">
        <div className="landing-footer-inner">
          <div className="landing-brand">
            <span className="landing-logo">◈</span> InsightFlow
          </div>
          <div className="landing-footer-links">
            <Link to="/login">Sign in</Link>
            <Link to="/projects">App</Link>
            <a href="#top">Back to top</a>
          </div>
          <div className="muted">© {new Date().getFullYear()} InsightFlow. All rights reserved.</div>
        </div>
      </footer>
    </div>
  )
}
