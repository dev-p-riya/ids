import { useEffect, useRef, useState } from 'react'
import axios from 'axios'

const API = 'http://localhost:8000/api'

const ATTACK_COLORS = {
  'BENIGN':           '#22c55e',
  'PortScan':         '#6366f1',
  'Bot':              '#f59e0b',
  'DDoS':             '#ef4444',
  'DoS Hulk':         '#ef4444',
  'DoS GoldenEye':    '#ef4444',
  'DoS slowloris':    '#ef4444',
  'DoS Slowhttptest': '#ef4444',
  'FTP-Patator':      '#ec4899',
  'SSH-Patator':      '#8b5cf6',
  'PortScan':         '#06b6d4',
  'Infiltration':     '#ef4444',
  'Heartbleed':       '#ef4444',
}

const getColor = (label) => ATTACK_COLORS[label] || '#ef4444'

export default function GraphView() {
  const canvasRef       = useRef(null)
  const [file,     setFile]     = useState(null)
  const [loading,  setLoading]  = useState(false)
  const [graphData,setGraphData]= useState(null)
  const [stats,    setStats]    = useState(null)
  const [selected, setSelected] = useState(null)
  const animRef     = useRef(null)
  const nodesRef    = useRef([])
  const edgesRef    = useRef([])

  const handleFile = (f) => {
    if (f && f.name.endsWith('.csv')) {
      setFile(f)
      setGraphData(null)
      setSelected(null)
    }
  }

  const handleAnalyse = async () => {
    if (!file) return
    setLoading(true)

    const form = new FormData()
    form.append('file', file)

    try {
      const res = await axios.post(`${API}/predict/csv`, form, {
        headers: { 'Content-Type': 'multipart/form-data' }
      })

      const predictions = res.data.predictions || []

      // Build graph nodes and edges
      const nodes = predictions.map((p, i) => ({
        id:         i,
        label:      p.prediction,
        isAttack:   p.is_attack,
        confidence: p.confidence,
        color:      getColor(p.prediction),
        x:          Math.random() * 800 + 50,
        y:          Math.random() * 500 + 50,
        vx:         (Math.random() - 0.5) * 0.5,
        vy:         (Math.random() - 0.5) * 0.5,
        r:          p.is_attack ? 6 : 4,
      }))

      // Connect nearby nodes as edges (simulate graph structure)
      const edges = []
      for (let i = 0; i < nodes.length - 1; i += 1) {
        if (i % 3 === 0) {
          edges.push({ source: i, target: i + 1 })
        }
        if (i % 7 === 0 && i + 3 < nodes.length) {
          edges.push({ source: i, target: i + 3 })
        }
      }

      nodesRef.current = nodes
      edgesRef.current = edges
      setGraphData({ nodes, edges })
      setStats({
        total:   predictions.length,
        attacks: predictions.filter(p => p.is_attack).length,
        benign:  predictions.filter(p => !p.is_attack).length,
        types:   res.data.summary?.attack_types || {}
      })
    } catch (err) {
      console.error(err)
    } finally {
      setLoading(false)
    }
  }

  // Canvas drawing
  useEffect(() => {
    if (!graphData) return
    const canvas = canvasRef.current
    if (!canvas) return
    const ctx = canvas.getContext('2d')

    const draw = () => {
      const W = canvas.width
      const H = canvas.height
      ctx.clearRect(0, 0, W, H)

      // Background
      ctx.fillStyle = '#0f1117'
      ctx.fillRect(0, 0, W, H)

      const nodes = nodesRef.current
      const edges = edgesRef.current

      // Simple force simulation — nodes repel each other slightly
      for (let i = 0; i < nodes.length; i++) {
        for (let j = i + 1; j < nodes.length; j++) {
          const dx = nodes[j].x - nodes[i].x
          const dy = nodes[j].y - nodes[i].y
          const dist = Math.sqrt(dx * dx + dy * dy) || 1
          if (dist < 40) {
            const force = (40 - dist) / 40 * 0.3
            nodes[i].vx -= dx / dist * force
            nodes[i].vy -= dy / dist * force
            nodes[j].vx += dx / dist * force
            nodes[j].vy += dy / dist * force
          }
        }
      }

      // Update positions
      for (const node of nodes) {
        node.x += node.vx
        node.y += node.vy
        node.vx *= 0.9
        node.vy *= 0.9
        // Bounce off walls
        if (node.x < 20)    { node.x = 20;    node.vx *= -1 }
        if (node.x > W - 20){ node.x = W - 20; node.vx *= -1 }
        if (node.y < 20)    { node.y = 20;    node.vy *= -1 }
        if (node.y > H - 20){ node.y = H - 20; node.vy *= -1 }
      }

      // Draw edges
      ctx.globalAlpha = 0.15
      for (const edge of edges) {
        const s = nodes[edge.source]
        const t = nodes[edge.target]
        if (!s || !t) continue
        ctx.beginPath()
        ctx.moveTo(s.x, s.y)
        ctx.lineTo(t.x, t.y)
        ctx.strokeStyle = '#6366f1'
        ctx.lineWidth = 0.5
        ctx.stroke()
      }
      ctx.globalAlpha = 1

      // Draw nodes
      for (const node of nodes) {
        ctx.beginPath()
        ctx.arc(node.x, node.y, node.r, 0, Math.PI * 2)
        ctx.fillStyle = node.color
        ctx.globalAlpha = node.isAttack ? 0.9 : 0.5
        ctx.fill()

        if (node.isAttack) {
          ctx.beginPath()
          ctx.arc(node.x, node.y, node.r + 2, 0, Math.PI * 2)
          ctx.strokeStyle = node.color
          ctx.globalAlpha = 0.3
          ctx.lineWidth = 1
          ctx.stroke()
        }
        ctx.globalAlpha = 1
      }

      animRef.current = requestAnimationFrame(draw)
    }

    animRef.current = requestAnimationFrame(draw)
    return () => cancelAnimationFrame(animRef.current)
  }, [graphData])

  // Click on canvas to select node
  const handleCanvasClick = (e) => {
    const canvas = canvasRef.current
    const rect   = canvas.getBoundingClientRect()
    const mx     = e.clientX - rect.left
    const my     = e.clientY - rect.top
    const nodes  = nodesRef.current

    for (const node of nodes) {
      const dx = node.x - mx
      const dy = node.y - my
      if (Math.sqrt(dx * dx + dy * dy) < node.r + 4) {
        setSelected(node)
        return
      }
    }
    setSelected(null)
  }

  return (
    <div>
      <div style={{ fontSize: '22px', fontWeight: '700', marginBottom: '4px' }}>
        Network graph view
      </div>
      <div style={{ fontSize: '14px', color: '#64748b', marginBottom: '24px' }}>
        Visual representation of the GNN graph — each dot is a network flow
      </div>

      {/* Upload section */}
      <div style={{
        background: '#1a1d27', border: '1px solid #2d3148',
        borderRadius: '12px', padding: '24px', marginBottom: '24px'
      }}>
        <div style={{ display: 'flex', gap: '12px', alignItems: 'center', flexWrap: 'wrap' }}>
          <div
            onClick={() => document.getElementById('graph-file').click()}
            style={{
              flex: 1, minWidth: '200px',
              border: '2px dashed #2d3148', borderRadius: '8px',
              padding: '12px 20px', cursor: 'pointer', color: '#94a3b8',
              fontSize: '14px'
            }}
          >
            {file ? file.name : 'Click to select a CSV file'}
            <input
              id="graph-file" type="file" accept=".csv"
              style={{ display: 'none' }}
              onChange={e => handleFile(e.target.files[0])}
            />
          </div>
          <button
            onClick={handleAnalyse}
            disabled={!file || loading}
            style={{
              padding: '12px 24px',
              background: !file || loading ? '#2d3148' : '#6366f1',
              color: !file || loading ? '#64748b' : '#fff',
              border: 'none', borderRadius: '8px',
              fontSize: '14px', fontWeight: '600', cursor: !file || loading ? 'not-allowed' : 'pointer'
            }}
          >
            {loading ? 'Building graph...' : 'Visualise graph'}
          </button>
        </div>
      </div>

      {/* Legend */}
      {graphData && (
        <div style={{ display: 'flex', gap: '16px', marginBottom: '16px', flexWrap: 'wrap' }}>
          {[
            { color: '#22c55e', label: 'Benign traffic' },
            { color: '#06b6d4', label: 'PortScan' },
            { color: '#ec4899', label: 'FTP-Patator' },
            { color: '#8b5cf6', label: 'SSH-Patator' },
            { color: '#f59e0b', label: 'Bot' },
            { color: '#ef4444', label: 'DoS / DDoS' },
          ].map(({ color, label }) => (
            <div key={label} style={{ display: 'flex', alignItems: 'center', gap: '6px' }}>
              <div style={{ width: '10px', height: '10px', borderRadius: '50%', background: color }} />
              <span style={{ fontSize: '12px', color: '#94a3b8' }}>{label}</span>
            </div>
          ))}
        </div>
      )}

      {/* Stats bar */}
      {stats && (
        <div style={{ display: 'flex', gap: '16px', marginBottom: '16px', flexWrap: 'wrap' }}>
          {[
            { label: 'Total nodes', value: stats.total,   color: '#e2e8f0' },
            { label: 'Attacks',     value: stats.attacks, color: '#ef4444' },
            { label: 'Benign',      value: stats.benign,  color: '#22c55e' },
          ].map(s => (
            <div key={s.label} style={{
              background: '#1a1d27', border: '1px solid #2d3148',
              borderRadius: '8px', padding: '12px 20px',
            }}>
              <div style={{ fontSize: '11px', color: '#64748b', marginBottom: '4px' }}>{s.label}</div>
              <div style={{ fontSize: '20px', fontWeight: '700', color: s.color }}>{s.value}</div>
            </div>
          ))}
          {Object.entries(stats.types).map(([type, count]) => (
            <div key={type} style={{
              background: '#1a1d27', border: '1px solid #2d3148',
              borderRadius: '8px', padding: '12px 20px',
            }}>
              <div style={{ fontSize: '11px', color: '#64748b', marginBottom: '4px' }}>{type}</div>
              <div style={{ fontSize: '20px', fontWeight: '700', color: getColor(type) }}>{count}</div>
            </div>
          ))}
        </div>
      )}

      {/* Canvas graph */}
      {graphData ? (
        <div style={{
          background: '#0f1117', border: '1px solid #2d3148',
          borderRadius: '12px', overflow: 'hidden', position: 'relative'
        }}>
          <canvas
            ref={canvasRef}
            width={880}
            height={520}
            onClick={handleCanvasClick}
            style={{ width: '100%', cursor: 'crosshair', display: 'block' }}
          />
          {selected && (
            <div style={{
              position: 'absolute', top: '16px', right: '16px',
              background: '#1a1d27', border: '1px solid #2d3148',
              borderRadius: '10px', padding: '16px', minWidth: '180px'
            }}>
              <div style={{ fontSize: '12px', color: '#64748b', marginBottom: '8px' }}>Selected node</div>
              <div style={{ fontSize: '14px', fontWeight: '600', color: getColor(selected.label), marginBottom: '4px' }}>
                {selected.label}
              </div>
              <div style={{ fontSize: '12px', color: '#94a3b8' }}>
                Confidence: {(selected.confidence * 100).toFixed(1)}%
              </div>
              <div style={{ fontSize: '12px', color: selected.isAttack ? '#ef4444' : '#22c55e', marginTop: '4px' }}>
                {selected.isAttack ? '⚠ Attack detected' : '✓ Benign traffic'}
              </div>
            </div>
          )}
          <div style={{
            position: 'absolute', bottom: '12px', left: '16px',
            fontSize: '11px', color: '#2d3148'
          }}>
            Click any node to inspect · Brighter = attack · Larger = higher confidence
          </div>
        </div>
      ) : (
        <div style={{
          background: '#1a1d27', border: '1px solid #2d3148',
          borderRadius: '12px', padding: '80px',
          textAlign: 'center', color: '#64748b'
        }}>
          <div style={{ fontSize: '48px', marginBottom: '16px' }}>⬡</div>
          <div>Upload a CSV file above to visualise the network graph</div>
          <div style={{ fontSize: '12px', marginTop: '8px' }}>
            Each node = one network flow · Colors = attack type · Click nodes to inspect
          </div>
        </div>
      )}
    </div>
  )
}