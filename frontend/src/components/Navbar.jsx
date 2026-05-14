import { Link, useLocation } from 'react-router-dom'

const styles = {
  nav: {
    background: '#1a1d27',
    borderBottom: '1px solid #2d3148',
    padding: '0 24px',
    display: 'flex',
    alignItems: 'center',
    height: '60px',
    gap: '32px',
  },
  brand: {
    fontSize: '18px',
    fontWeight: '700',
    color: '#6366f1',
    marginRight: '16px',
  },
  link: {
    fontSize: '14px',
    color: '#94a3b8',
    padding: '6px 12px',
    borderRadius: '6px',
    transition: 'all 0.2s',
  },
  activeLink: {
    fontSize: '14px',
    color: '#e2e8f0',
    padding: '6px 12px',
    borderRadius: '6px',
    background: '#2d3148',
  },
  dot: {
    width: '8px',
    height: '8px',
    borderRadius: '50%',
    background: '#22c55e',
    marginLeft: 'auto',
    boxShadow: '0 0 6px #22c55e',
  }
}

export default function Navbar() {
  const location = useLocation()

  const linkStyle = (path) =>
    location.pathname === path ? styles.activeLink : styles.link

  return (
    <nav style={styles.nav}>
      <span style={styles.brand}>⬡ IDS</span>
      <Link to="/"       style={linkStyle('/')}>Dashboard</Link>
      <Link to="/upload" style={linkStyle('/upload')}>Analyse</Link>
      <Link to="/graph"  style={linkStyle('/graph')}>Graph</Link>
      <Link to="/alerts" style={linkStyle('/alerts')}>Alerts</Link>
      <div style={styles.dot} title="Backend connected" />
    </nav>
  )
}