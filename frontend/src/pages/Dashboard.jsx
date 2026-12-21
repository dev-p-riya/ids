import { useEffect, useState } from 'react'
import axios from 'axios'
import { PieChart, Pie, Cell, Tooltip, ResponsiveContainer } from 'recharts'

const API = 'http://localhost:8000/api'
const COLORS = ['#ef4444', '#f59e0b', '#6366f1', '#22c55e', '#06b6d4', '#ec4899']

export default function Dashboard() {
  const [summary, setSummary] = useState(null)
  const [alerts,  setAlerts]  = useState([])
  const [loading, setLoading] = useState(true)
  const [error,   setError]   = useState(null)

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [sumRes, alertRes] = await Promise.all([
          axios.get(`${API}/alerts/summary`),
          axios.get(`${API}/alerts`)
        ])
        setSummary(sumRes.data)
        setAlerts(alertRes.data.alerts || [])
      } catch (err) {
        setError('Could not reach backend')
        console.error(err)
      } finally {
        setLoading(false)
      }
    }

    fetchData()
    const interval = setInterval(fetchData, 15000)
    return () => clearInterval(interval)
  }, [])

  const pieData = summary
    ? Object.entries(summary.by_type || {}).map(([name, value]) => ({ name, value }))
    : []

  if (loading) return <div style={{ color: '#64748b', padding: '40px' }}>Loading...</div>
  if (error)   return <div style={{ color: '#ef4444', padding: '40px' }}>{error}</div>

  return (
    <div>
      <div style={{ fontSize: '22px', fontWeight: '700', marginBottom: '4px' }}>
        Network Intrusion Detection
      </div>
      <div style={{ fontSize: '14px', color: '#64748b', marginBottom: '24px' }}>
        Real-time GNN-based threat monitoring
      </div>

      {/* Stat cards */}
      <div style={{ display: 'flex', gap: '16px', marginBottom: '24px', flexWrap: 'wrap' }}>
        {[
          { label: 'Total alerts',    value: summary?.total_alerts    ?? 0, color: '#ef4444' },
          { label: 'High severity',   value: summary?.by_severity?.high   ?? 0, color: '#ef4444' },
          { label: 'Medium severity', value: summary?.by_severity?.medium ?? 0, color: '#f59e0b' },
          { label: 'Low severity',    value: summary?.by_severity?.low    ?? 0, color: '#6366f1' },
        ].map((s, i) => (
          <div key={i} style={{
            flex: 1, minWidth: '160px',
            background: '#1a1d27',
            border: '1px solid #2d3148',
            borderRadius: '12px',
            padding: '20px 24px',
          }}>
            <div style={{ fontSize: '12px', color: '#64748b', textTransform: 'uppercase', marginBottom: '8px' }}>
              {s.label}
            </div>
            <div style={{ fontSize: '32px', fontWeight: '700', color: s.color }}>
              {s.value}
            </div>
          </div>
        ))}
      </div>

      {/* Pie chart */}
      {pieData.length > 0 ? (
        <div style={{
          background: '#1a1d27',
          border: '1px solid #2d3148',
          borderRadius: '12px',
          padding: '24px',
          marginBottom: '24px',
        }}>
          <div style={{ fontSize: '14px', fontWeight: '600', color: '#94a3b8', marginBottom: '16px' }}>
            Attack type distribution
          </div>
          <ResponsiveContainer width="100%" height={280}>
            <PieChart>
              <Pie
                data={pieData}
                dataKey="value"
                nameKey="name"
                cx="50%"
                cy="50%"
                outerRadius={100}
                label={({ name, percent }) => `${name} ${(percent * 100).toFixed(0)}%`}
                labelLine={true}
              >
                {pieData.map((_, i) => (
                  <Cell key={i} fill={COLORS[i % COLORS.length]} />
                ))}
              </Pie>
              <Tooltip
                contentStyle={{ background: '#1a1d27', border: '1px solid #2d3148', color: '#e2e8f0' }}
              />
            </PieChart>
          </ResponsiveContainer>
        </div>
      ) : (
        <div style={{
          background: '#1a1d27',
          border: '1px solid #2d3148',
          borderRadius: '12px',
          padding: '40px',
          marginBottom: '24px',
          textAlign: 'center',
          color: '#64748b'
        }}>
          No attack data yet — upload a CSV file to start detecting
        </div>
      )}

      {/* Recent alerts table */}
      <div style={{
        background: '#1a1d27',
        border: '1px solid #2d3148',
        borderRadius: '12px',
        padding: '24px',
      }}>
        <div style={{ fontSize: '14px', fontWeight: '600', color: '#94a3b8', marginBottom: '16px' }}>
          Recent alerts ({alerts.length} total)
        </div>
        {alerts.length === 0 ? (
          <div style={{ color: '#64748b', textAlign: 'center', padding: '24px' }}>
            No alerts yet — run an analysis first
          </div>
        ) : (
          <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '13px' }}>
            <thead>
              <tr style={{ borderBottom: '1px solid #2d3148' }}>
                {['#', 'Time', 'Attack type', 'Severity', 'Confidence', 'Source'].map(h => (
                  <th key={h} style={{ textAlign: 'left', padding: '10px 16px', color: '#64748b', fontSize: '11px', textTransform: 'uppercase' }}>
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {alerts.slice(0, 10).map((alert, i) => (
                <tr key={i} style={{ borderBottom: '1px solid #1e2235' }}>
                  <td style={{ padding: '10px 16px', color: '#64748b' }}>{alert.id}</td>
                  <td style={{ padding: '10px 16px', color: '#e2e8f0' }}>
                    {new Date(alert.timestamp).toLocaleTimeString()}
                  </td>
                  <td style={{ padding: '10px 16px', color: '#ef4444', fontWeight: '600' }}>
                    {alert.prediction}
                  </td>
                  <td style={{ padding: '10px 16px' }}>
                    <span style={{
                      padding: '2px 10px', borderRadius: '999px', fontSize: '11px', fontWeight: '600',
                      background: alert.severity === 'high' ? '#ef444422' : alert.severity === 'medium' ? '#f59e0b22' : '#6366f122',
                      color: alert.severity === 'high' ? '#ef4444' : alert.severity === 'medium' ? '#f59e0b' : '#818cf8',
                    }}>
                      {alert.severity}
                    </span>
                  </td>
                  <td style={{ padding: '10px 16px', color: '#e2e8f0' }}>
                    {(alert.confidence * 100).toFixed(1)}%
                  </td>
                  <td style={{ padding: '10px 16px', color: '#64748b' }}>
                    {alert.source}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  )
}