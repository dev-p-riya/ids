export default function AlertTable({ alerts }) {
  if (!alerts || alerts.length === 0) {
    return (
      <div style={{ textAlign: 'center', padding: '40px', color: '#64748b' }}>
        No alerts found
      </div>
    )
  }

  return (
    <div style={{ overflowX: 'auto' }}>
      <table style={{ width: '100%', borderCollapse: 'collapse', fontSize: '13px' }}>
        <thead>
          <tr style={{ borderBottom: '1px solid #2d3148' }}>
            <th style={{ textAlign: 'left', padding: '10px 16px', color: '#64748b', fontSize: '11px' }}>#</th>
            <th style={{ textAlign: 'left', padding: '10px 16px', color: '#64748b', fontSize: '11px' }}>Time</th>
            <th style={{ textAlign: 'left', padding: '10px 16px', color: '#64748b', fontSize: '11px' }}>Attack type</th>
            <th style={{ textAlign: 'left', padding: '10px 16px', color: '#64748b', fontSize: '11px' }}>Severity</th>
            <th style={{ textAlign: 'left', padding: '10px 16px', color: '#64748b', fontSize: '11px' }}>Confidence</th>
            <th style={{ textAlign: 'left', padding: '10px 16px', color: '#64748b', fontSize: '11px' }}>Source</th>
          </tr>
        </thead>
        <tbody>
          {alerts.map((alert, i) => (
            <tr key={i} style={{ borderBottom: '1px solid #1e2235' }}>
              <td style={{ padding: '12px 16px', color: '#64748b' }}>{alert.id || i + 1}</td>
              <td style={{ padding: '12px 16px', color: '#e2e8f0' }}>
                {alert.timestamp ? new Date(alert.timestamp).toLocaleTimeString() : '-'}
              </td>
              <td style={{ padding: '12px 16px', color: '#e2e8f0', fontWeight: '500' }}>
                {alert.prediction || '-'}
              </td>
              <td style={{ padding: '12px 16px' }}>
                <span style={{
                  padding: '2px 10px',
                  borderRadius: '999px',
                  fontSize: '11px',
                  fontWeight: '600',
                  background: alert.severity === 'high' ? '#ef444422' :
                              alert.severity === 'medium' ? '#f59e0b22' : '#6366f122',
                  color: alert.severity === 'high' ? '#ef4444' :
                         alert.severity === 'medium' ? '#f59e0b' : '#6366f1',
                }}>
                  {alert.severity || 'low'}
                </span>
              </td>
              <td style={{ padding: '12px 16px', color: '#e2e8f0' }}>
                {alert.confidence ? (alert.confidence * 100).toFixed(1) + '%' : '-'}
              </td>
              <td style={{ padding: '12px 16px', color: '#64748b' }}>
                {alert.source || '-'}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}