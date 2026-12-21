import { useEffect, useState } from 'react'
import axios from 'axios'
import AlertTable from '../components/AlertTable'

const API = 'http://localhost:8000/api'

const styles = {
  heading: { fontSize: '22px', fontWeight: '700', marginBottom: '4px' },
  sub:     { fontSize: '14px', color: '#64748b', marginBottom: '24px' },
  card:    {
    background: '#1a1d27',
    border: '1px solid #2d3148',
    borderRadius: '12px',
    padding: '24px',
  },
  topRow: {
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    marginBottom: '16px',
  },
  cardTitle: { fontSize: '14px', fontWeight: '600', color: '#94a3b8' },
  btn: (color = '#ef4444') => ({
    padding: '8px 18px',
    background: 'transparent',
    color,
    border: `1px solid ${color}44`,
    borderRadius: '8px',
    fontSize: '13px',
    fontWeight: '600',
    cursor: 'pointer',
  })
}

export default function Alerts() {
  const [alerts,  setAlerts]  = useState([])
  const [loading, setLoading] = useState(true)

  const fetchAlerts = async () => {
    try {
      const res = await axios.get(`${API}/alerts`)
      setAlerts(res.data.alerts || [])
    } catch (err) {
      console.error(err)
    } finally {
      setLoading(false)
    }
  }

  const clearAlerts = async () => {
    if (!window.confirm('Clear all alerts?')) return
    await axios.delete(`${API}/alerts`)
    setAlerts([])
  }

  useEffect(() => {
    fetchAlerts()
  }, [])

  return (
    <div>
      <div style={styles.heading}>Alert history</div>
      <div style={styles.sub}>All detected intrusions saved by the system</div>

      <div style={styles.card}>
        <div style={styles.topRow}>
          <div style={styles.cardTitle}>
            {loading ? 'Loading...' : `${alerts.length} alerts total`}
          </div>
          <div style={{ display: 'flex', gap: '10px' }}>
            <button style={styles.btn('#6366f1')} onClick={fetchAlerts}>
              Refresh
            </button>
            <button style={styles.btn('#ef4444')} onClick={clearAlerts}>
              Clear all
            </button>
          </div>
        </div>
        <AlertTable alerts={alerts} />
      </div>
    </div>
  )
}