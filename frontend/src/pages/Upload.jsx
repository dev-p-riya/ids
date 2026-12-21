import { useState } from 'react'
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
    marginBottom: '24px',
  },
  dropzone: (dragging) => ({
    border: `2px dashed ${dragging ? '#6366f1' : '#2d3148'}`,
    borderRadius: '12px',
    padding: '48px',
    textAlign: 'center',
    cursor: 'pointer',
    transition: 'all 0.2s',
    background: dragging ? '#6366f111' : 'transparent',
    marginBottom: '16px',
  }),
  btn: (color = '#6366f1', disabled = false) => ({
    padding: '10px 24px',
    background: disabled ? '#2d3148' : color,
    color: disabled ? '#64748b' : '#fff',
    border: 'none',
    borderRadius: '8px',
    fontSize: '14px',
    fontWeight: '600',
    cursor: disabled ? 'not-allowed' : 'pointer',
    transition: 'all 0.2s',
  }),
  statRow: {
    display: 'flex',
    gap: '16px',
    marginBottom: '24px',
    flexWrap: 'wrap',
  },
  stat: (color) => ({
    flex: 1,
    minWidth: '140px',
    background: '#0f1117',
    border: `1px solid ${color}33`,
    borderRadius: '10px',
    padding: '16px',
  }),
  statVal: (color) => ({
    fontSize: '28px',
    fontWeight: '700',
    color,
    lineHeight: 1,
    marginBottom: '4px',
  }),
  statLbl: {
    fontSize: '12px',
    color: '#64748b',
  }
}

export default function Upload() {
  const [file,     setFile]     = useState(null)
  const [dragging, setDragging] = useState(false)
  const [loading,  setLoading]  = useState(false)
  const [result,   setResult]   = useState(null)
  const [error,    setError]    = useState(null)

  const handleFile = (f) => {
    if (f && f.name.endsWith('.csv')) {
      setFile(f)
      setResult(null)
      setError(null)
    } else {
      setError('Please select a CSV file')
    }
  }

  const handleDrop = (e) => {
    e.preventDefault()
    setDragging(false)
    handleFile(e.dataTransfer.files[0])
  }

  const handleAnalyse = async () => {
    if (!file) return
    setLoading(true)
    setError(null)

    const form = new FormData()
    form.append('file', file)

    try {
      const res = await axios.post(`${API}/predict/csv`, form, {
        headers: { 'Content-Type': 'multipart/form-data' }
      })
      setResult(res.data)
    } catch (err) {
      setError(err.response?.data?.detail || 'Analysis failed')
    } finally {
      setLoading(false)
    }
  }

  // Convert predictions to alert format for the table
  const attackAlerts = result && result.predictions
    ? result.predictions
        .filter(p => p.is_attack === true)
        .map((p, i) => ({
          id:         i + 1,
          timestamp:  new Date().toISOString(),
          prediction: p.prediction,
          severity:   p.severity || 'low',
          confidence: p.confidence,
          source:     file ? file.name : 'upload'
        }))
    : []

  console.log('result:', result)
  console.log('attackAlerts:', attackAlerts)

  return (
    <div>
      <div style={styles.heading}>Analyse network capture</div>
      <div style={styles.sub}>Upload a CSV file to detect intrusions using the GNN model</div>

      <div style={styles.card}>
        <div
          style={styles.dropzone(dragging)}
          onDragOver={(e) => { e.preventDefault(); setDragging(true) }}
          onDragLeave={() => setDragging(false)}
          onDrop={handleDrop}
          onClick={() => document.getElementById('file-input').click()}
        >
          <div style={{ fontSize: '32px', marginBottom: '12px' }}>📂</div>
          <div style={{ fontSize: '15px', marginBottom: '6px', color: '#94a3b8' }}>
            {file ? file.name : 'Drop a CSV file here or click to browse'}
          </div>
          <div style={{ fontSize: '12px', color: '#64748b' }}>
            Network flow CSV files supported
          </div>
          <input
            id="file-input"
            type="file"
            accept=".csv"
            style={{ display: 'none' }}
            onChange={(e) => handleFile(e.target.files[0])}
          />
        </div>

        <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
          <button
            style={styles.btn('#6366f1', !file || loading)}
            onClick={handleAnalyse}
            disabled={!file || loading}
          >
            {loading ? 'Analysing...' : 'Run analysis'}
          </button>
          {file && (
            <button
              style={styles.btn('#2d3148')}
              onClick={() => { setFile(null); setResult(null) }}
            >
              Clear
            </button>
          )}
        </div>

        {error && (
          <div style={{ marginTop: '16px', color: '#ef4444', fontSize: '14px' }}>
            {error}
          </div>
        )}
      </div>

      {result && (
        <>
          <div style={styles.statRow}>
            <div style={styles.stat('#22c55e')}>
              <div style={styles.statVal('#22c55e')}>{result.total_flows}</div>
              <div style={styles.statLbl}>Total flows analysed</div>
            </div>
            <div style={styles.stat('#22c55e')}>
              <div style={styles.statVal('#22c55e')}>{result.benign_found}</div>
              <div style={styles.statLbl}>Benign flows</div>
            </div>
            <div style={styles.stat('#ef4444')}>
              <div style={styles.statVal('#ef4444')}>{result.attacks_found}</div>
              <div style={styles.statLbl}>Attacks detected</div>
            </div>
            <div style={styles.stat('#ef4444')}>
              <div style={styles.statVal('#ef4444')}>
                {result.summary?.high_severity ?? 0}
              </div>
              <div style={styles.statLbl}>High severity</div>
            </div>
          </div>

          {result.summary?.attack_types &&
            Object.keys(result.summary.attack_types).length > 0 && (
            <div style={styles.card}>
              <div style={{ fontSize: '14px', fontWeight: '600',
                color: '#94a3b8', marginBottom: '12px' }}>
                Attack types found
              </div>
              <div style={{ display: 'flex', gap: '10px', flexWrap: 'wrap' }}>
                {Object.entries(result.summary.attack_types).map(([type, count]) => (
                  <div key={type} style={{
                    background: '#ef444422',
                    border: '1px solid #ef444444',
                    borderRadius: '8px',
                    padding: '8px 16px',
                    fontSize: '13px',
                  }}>
                    <span style={{ color: '#ef4444', fontWeight: '600' }}>{type}</span>
                    <span style={{ color: '#64748b', marginLeft: '8px' }}>×{count}</span>
                  </div>
                ))}
              </div>
            </div>
          )}

          <div style={styles.card}>
            <div style={{ fontSize: '14px', fontWeight: '600',
              color: '#94a3b8', marginBottom: '16px' }}>
              Detected attacks ({attackAlerts.length})
            </div>
            <div style={{ overflowX: 'auto' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '13px' }}>
                <thead>
                  <tr style={{ borderBottom: '1px solid #2d3148' }}>
                    <th style={{ textAlign: 'left', padding: '10px 16px', color: '#64748b', fontSize: '11px', textTransform: 'uppercase' }}>#</th>
                    <th style={{ textAlign: 'left', padding: '10px 16px', color: '#64748b', fontSize: '11px', textTransform: 'uppercase' }}>Attack type</th>
                    <th style={{ textAlign: 'left', padding: '10px 16px', color: '#64748b', fontSize: '11px', textTransform: 'uppercase' }}>Severity</th>
                    <th style={{ textAlign: 'left', padding: '10px 16px', color: '#64748b', fontSize: '11px', textTransform: 'uppercase' }}>Confidence</th>
                    <th style={{ textAlign: 'left', padding: '10px 16px', color: '#64748b', fontSize: '11px', textTransform: 'uppercase' }}>Source</th>
                  </tr>
                </thead>
                <tbody>
                  {attackAlerts.slice(0, 100).map((a, i) => (
                    <tr key={i} style={{ borderBottom: '1px solid #1e2235', background: i % 2 === 0 ? 'transparent' : '#ffffff05' }}>
                      <td style={{ padding: '10px 16px', color: '#64748b' }}>{i + 1}</td>
                      <td style={{ padding: '10px 16px', color: '#ef4444', fontWeight: '600' }}>{a.prediction}</td>
                      <td style={{ padding: '10px 16px' }}>
                        <span style={{
                          padding: '2px 10px',
                          borderRadius: '999px',
                          fontSize: '11px',
                          fontWeight: '600',
                          background: a.severity === 'high' ? '#ef444422' : a.severity === 'medium' ? '#f59e0b22' : '#6366f122',
                          color: a.severity === 'high' ? '#ef4444' : a.severity === 'medium' ? '#f59e0b' : '#818cf8',
                        }}>
                          {a.severity}
                        </span>
                      </td>
                      <td style={{ padding: '10px 16px', color: '#e2e8f0' }}>
                        {(a.confidence * 100).toFixed(1)}%
                      </td>
                      <td style={{ padding: '10px 16px', color: '#64748b' }}>{a.source}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
              {attackAlerts.length > 100 && (
                <div style={{ padding: '12px 16px', color: '#64748b', fontSize: '12px', textAlign: 'center' }}>
                  Showing 100 of {attackAlerts.length} attacks
                </div>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  )
}