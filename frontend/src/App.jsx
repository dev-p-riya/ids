import { BrowserRouter, Routes, Route } from 'react-router-dom'
import Navbar from './components/Navbar'
import Dashboard from './pages/Dashboard'
import Upload from './pages/Upload'
import Alerts from './pages/Alerts'
import GraphView from './pages/GraphView'

export default function App() {
  return (
    <BrowserRouter>
      <div style={{ display: 'flex', flexDirection: 'column', minHeight: '100vh' }}>
        <Navbar />
        <main style={{ flex: 1, padding: '24px', maxWidth: '1200px', margin: '0 auto', width: '100%' }}>
          <Routes>
            <Route path="/"        element={<Dashboard />} />
            <Route path="/upload"  element={<Upload />} />
            <Route path="/alerts"  element={<Alerts />} />
            <Route path="/graph"   element={<GraphView />} />
          </Routes>
        </main>
      </div>
    </BrowserRouter>
  )
}