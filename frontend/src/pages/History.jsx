import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import api from '../services/api'
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer
} from 'recharts'
import { Leaf, ChevronRight, Filter, TrendingDown, TrendingUp } from 'lucide-react'

const SEVERITY_COLORS = {
  none: '#4ade80', low: '#86efac', moderate: '#fbbf24', high: '#fb923c', critical: '#ef4444'
}

export default function History() {
  const [history, setHistory] = useState([])
  const [timeline, setTimeline] = useState([])
  const [loading, setLoading] = useState(true)
  const [filter, setFilter] = useState('all')
  const navigate = useNavigate()

  useEffect(() => {
    const fetchData = async () => {
      try {
        const [histRes, timeRes] = await Promise.all([api.history.list(), api.history.timeline()])
        setHistory(histRes.data || [])
        setTimeline(timeRes.data || [])
      } catch {
        setHistory([])
        setTimeline([])
      } finally {
        setLoading(false)
      }
    }
    fetchData()
  }, [])

  const filtered = filter === 'all' ? history : history.filter(s =>
    filter === 'disease' ? s.severity_level !== 'none' :
    filter === 'healthy' ? s.severity_level === 'none' :
    filter === 'unverified' ? !s.verified : true
  )

  const avgSeverity = history.length ? (history.reduce((a, s) => a + (s.severity_pct || 0), 0) / history.length).toFixed(1) : 0
  const diseaseCount = history.filter(s => s.severity_level !== 'none').length

  return (
    <div className="page animate-fade-in">
      <div style={{ marginBottom: '1.5rem' }}>
        <h1 style={{ fontSize: '1.75rem', marginBottom: '0.4rem' }}>Farm History</h1>
        <p className="text-secondary text-sm">Track your crop health over time — every scan, every diagnosis</p>
      </div>

      {/* Stats */}
      <div className="grid-4 mb-6">
        {[
          { label: 'Total Scans', value: history.length, color: '#4ade80' },
          { label: 'Disease Detected', value: diseaseCount, color: '#fbbf24' },
          { label: 'Avg Severity', value: `${avgSeverity}%`, color: '#60a5fa' },
          { label: 'Verified', value: history.filter(s => s.verified).length, color: '#86efac' },
        ].map(({ label, value, color }) => (
          <div key={label} className="card" style={{ textAlign: 'center' }}>
            <div style={{ fontSize: '1.85rem', fontWeight: 800, color: color, fontFamily: 'Outfit, sans-serif' }}>
              {value}
            </div>
            <div className="text-xs text-muted mt-1">{label}</div>
          </div>
        ))}
      </div>

      {/* Severity Timeline */}
      {timeline.length > 1 && (
        <div className="chart-container mb-6">
          <div className="chart-title">📊 Severity Over Time</div>
          <ResponsiveContainer width="100%" height={180}>
            <LineChart data={[...timeline].reverse()}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
              <XAxis dataKey="date" tick={{ fill: 'rgba(134,239,172,0.5)', fontSize: 10 }} tickLine={false}
                tickFormatter={(d) => new Date(d).toLocaleDateString('en-IN', { month: 'short', day: 'numeric' })} />
              <YAxis tick={{ fill: 'rgba(134,239,172,0.5)', fontSize: 10 }} tickLine={false} domain={[0, 100]}
                tickFormatter={(v) => `${v}%`} />
              <Tooltip
                contentStyle={{ background: 'var(--color-surface)', border: '1px solid var(--color-border)', borderRadius: 8, color: 'var(--color-text)', fontSize: 11 }}
                formatter={(v) => [`${v}%`, 'Severity']}
                labelFormatter={(d) => new Date(d).toLocaleDateString('en-IN')}
              />
              <Line type="monotone" dataKey="severity_pct" stroke="#4ade80" strokeWidth={2} dot={{ fill: '#4ade80', r: 4 }} activeDot={{ r: 6 }} />
            </LineChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* Filter */}
      <div className="flex items-center gap-2 mb-4" style={{ flexWrap: 'wrap' }}>
        <Filter size={14} color="var(--color-text-muted)" />
        {['all', 'disease', 'healthy', 'unverified'].map((f) => (
          <button
            key={f}
            onClick={() => setFilter(f)}
            className={`btn btn-sm ${filter === f ? 'btn-primary' : 'btn-secondary'}`}
            style={{ textTransform: 'capitalize', padding: '0.4rem 0.875rem' }}
          >
            {f}
          </button>
        ))}
      </div>

      {/* Scan List */}
      {loading ? (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
          {[1,2,3,4].map(i => <div key={i} className="skeleton" style={{ height: 72, borderRadius: 12 }} />)}
        </div>
      ) : filtered.length === 0 ? (
        <div className="text-center" style={{ padding: '3rem' }}>
          <div style={{ fontSize: '2.5rem', marginBottom: '1rem' }}>🌿</div>
          <div className="text-secondary">No scans match this filter</div>
          <button onClick={() => navigate('/scan')} className="btn btn-primary mt-4">Scan a Leaf</button>
        </div>
      ) : (
        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
          {filtered.map((scan) => {
            const color = SEVERITY_COLORS[scan.severity_level] || 'var(--color-primary)'
            return (
              <div
                key={scan.scan_id}
                onClick={() => navigate(`/results/${scan.scan_id}`)}
                style={{
                  background: 'var(--color-surface)',
                  border: '1px solid var(--color-border)',
                  borderLeft: `3px solid ${color}`,
                  borderRadius: 'var(--radius)',
                  padding: '1rem 1.25rem',
                  display: 'flex', alignItems: 'center', gap: '1rem',
                  cursor: 'pointer', transition: 'var(--transition)',
                }}
                onMouseEnter={(e) => e.currentTarget.style.background = 'var(--color-surface-2)'}
                onMouseLeave={(e) => e.currentTarget.style.background = 'var(--color-surface)'}
              >
                <div style={{ width: 44, height: 44, borderRadius: 10, background: `${color}15`, display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0, border: `1px solid ${color}30` }}>
                  <Leaf size={20} color={color} />
                </div>
                <div style={{ flex: 1, minWidth: 0 }}>
                  <div className="font-semibold truncate">{scan.disease_name || 'Unknown'}</div>
                  <div className="flex items-center gap-3 mt-1" style={{ flexWrap: 'wrap' }}>
                    <span className="text-xs text-muted">{new Date(scan.created_at).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' })}</span>
                    {scan.verified && <span className="badge badge-green" style={{ fontSize: '0.6rem' }}>✓ Verified</span>}
                    {scan.treatment_applied === true && <span className="badge badge-blue" style={{ fontSize: '0.6rem' }}>💊 Treated</span>}
                    {scan.treatment_applied === false && <span className="badge badge-amber" style={{ fontSize: '0.6rem' }}>⚠ Untreated</span>}
                  </div>
                </div>
                <div style={{ textAlign: 'right', flexShrink: 0 }}>
                  <div className="font-semibold" style={{ color }}>{(scan.severity_pct || 0).toFixed(1)}%</div>
                  <div className="text-xs text-muted capitalize">{scan.severity_level}</div>
                  {scan.yield_loss_pct > 0 && (
                    <div className="text-xs" style={{ color: 'var(--color-amber)' }}>-{scan.yield_loss_pct?.toFixed(0)}% yield</div>
                  )}
                </div>
                <ChevronRight size={16} color="var(--color-text-muted)" />
              </div>
            )
          })}
        </div>
      )}
    </div>
  )
}
