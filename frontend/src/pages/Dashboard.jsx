import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuthStore } from '../store'
import api from '../services/api'
import { Scan, TrendingUp, AlertTriangle, History, ChevronRight, Leaf, Shield, Activity, Calendar, ArrowRight } from 'lucide-react'
import { AreaChart, Area, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer } from 'recharts'

export default function Dashboard() {
  const { farmer } = useAuthStore()
  const navigate = useNavigate()
  const [history, setHistory] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const fetchData = async () => {
      try {
        const res = await api.history.list()
        setHistory(res.data || [])
      } catch {
        setHistory([])
      } finally {
        setLoading(false)
      }
    }
    fetchData()
  }, [])

  const totalScans = history.length
  const diseaseFound = history.filter(s => s.severity_level && s.severity_level !== 'none').length
  const healthyScans = history.filter(s => s.severity_level === 'none').length
  const avgSeverity = history.length ? (history.reduce((a, s) => a + (s.severity_pct || 0), 0) / history.length).toFixed(1) : 0

  const stats = [
    { label: 'Total Crop Scans', value: totalScans, icon: Scan, color: 'var(--color-primary)' },
    { label: 'Diseases Detected', value: diseaseFound, icon: AlertTriangle, color: 'var(--color-amber)' },
    { label: 'Healthy Crops', value: healthyScans, icon: Leaf, color: 'var(--color-primary)' },
    { label: 'Average Severity', value: `${avgSeverity}%`, icon: Activity, color: 'var(--color-blue)' },
  ]

  // Timeline chart data from real user history
  const chartData = history.length
    ? history.slice(0, 10).reverse().map((s, idx) => ({
        name: `Scan ${idx + 1}`,
        severity: s.severity_pct || 0,
        spread: Math.round((s.spread_7d || 0) * 100),
      }))
    : [
        { name: 'Day 1', severity: 0, spread: 0 },
        { name: 'Day 2', severity: 0, spread: 0 },
        { name: 'Day 3', severity: 0, spread: 0 },
      ]

  const timeOfDay = new Date().getHours()
  const greeting = timeOfDay < 12 ? 'Good morning' : timeOfDay < 17 ? 'Good afternoon' : 'Good evening'

  return (
    <div className="page animate-fade-in">
      {/* Greeting Header */}
      <div style={{ marginBottom: '2rem', display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', flexWrap: 'wrap', gap: '1rem' }}>
        <div>
          <p className="text-muted text-xs font-mono mb-1">{new Date().toLocaleDateString('en-IN', { weekday: 'long', year: 'numeric', month: 'long', day: 'numeric' })}</p>
          <h1 style={{ fontSize: '1.85rem', marginBottom: '0.25rem', fontFamily: 'Outfit, sans-serif' }}>
            {greeting}, <span style={{ color: 'var(--color-primary)' }}>{farmer?.name?.split(' ')[0] || 'Farmer'}</span>
          </h1>
          <p className="text-secondary text-sm">
            {farmer?.district ? `Plot Location: ${farmer.district}${farmer.state ? ', ' + farmer.state : ''}` : 'Personalized Farm Health Intelligence'}
          </p>
        </div>

        <button
          onClick={() => navigate('/scan')}
          className="btn btn-primary"
          style={{ padding: '12px 24px', fontSize: '0.95rem', boxShadow: '0 4px 16px rgba(74,222,128,0.25)' }}
        >
          <Scan size={18} /> Scan New Leaf <ArrowRight size={16} />
        </button>
      </div>

      {/* KPI Stats Grid */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(220px, 1fr))', gap: '1.25rem', marginBottom: '2rem' }}>
        {stats.map((st, idx) => {
          const IconComp = st.icon
          return (
            <div key={idx} className="card" style={{ padding: '1.25rem', background: 'var(--color-surface)', border: '1px solid var(--color-border)', borderRadius: 'var(--radius-lg)' }}>
              <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '0.75rem' }}>
                <span className="text-xs font-semibold" style={{ color: 'var(--color-text-muted)', textTransform: 'uppercase', letterSpacing: '0.05em' }}>{st.label}</span>
                <div style={{ width: '32px', height: '32px', borderRadius: '8px', background: 'var(--color-surface-2)', display: 'flex', alignItems: 'center', justifyContent: 'center', color: st.color }}>
                  <IconComp size={18} />
                </div>
              </div>
              <div style={{ fontSize: '1.75rem', fontWeight: 800, color: 'var(--color-text)', fontFamily: 'Outfit, sans-serif' }}>
                {st.value}
              </div>
            </div>
          )
        })}
      </div>

      {/* Interactive Severity Timeline Chart */}
      <div className="card mb-6" style={{ padding: '1.5rem', background: 'var(--color-surface)', border: '1px solid var(--color-border)', borderRadius: 'var(--radius-lg)' }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.25rem', flexWrap: 'wrap', gap: '8px' }}>
          <div>
            <div className="font-semibold text-sm" style={{ color: 'var(--color-text)' }}>📊 Crop Health & Severity Progression Timeline</div>
            <div className="text-xs text-muted">Historical disease severity % and projected spread over time</div>
          </div>
          <span className="badge badge-green">Live Telemetry</span>
        </div>

        <div style={{ width: '100%', height: 240 }}>
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={chartData}>
              <defs>
                <linearGradient id="dashSevGrad" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="var(--color-primary)" stopOpacity={0.4} />
                  <stop offset="95%" stopColor="var(--color-primary)" stopOpacity={0} />
                </linearGradient>
              </defs>
              <CartesianGrid strokeDasharray="3 3" stroke="var(--color-border)" />
              <XAxis dataKey="name" tick={{ fill: 'var(--color-text-muted)', fontSize: 11 }} />
              <YAxis tickFormatter={(v) => `${v}%`} tick={{ fill: 'var(--color-text-muted)', fontSize: 11 }} domain={[0, 100]} />
              <Tooltip contentStyle={{ background: 'var(--color-surface)', border: '1px solid var(--color-border)', borderRadius: 8, color: 'var(--color-text)', fontSize: 12 }} />
              <Area type="monotone" dataKey="severity" stroke="var(--color-primary)" strokeWidth={2} fill="url(#dashSevGrad)" />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Recent Scans List & Quick Actions */}
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: '1.5rem' }}>
        {/* Recent Scans */}
        <div className="card" style={{ padding: '1.5rem', background: 'var(--color-surface)', border: '1px solid var(--color-border)', borderRadius: 'var(--radius-lg)' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
            <div className="font-semibold text-sm">🌿 Recent Scans</div>
            <button onClick={() => navigate('/history')} className="btn btn-ghost btn-sm" style={{ color: 'var(--color-primary)', fontSize: '0.8rem' }}>
              View All <ChevronRight size={14} />
            </button>
          </div>

          {loading ? (
            <div className="text-muted text-xs text-center py-4">Loading your scans...</div>
          ) : history.length === 0 ? (
            <div className="text-center py-8" style={{ border: '1px dashed var(--color-border)', borderRadius: '12px' }}>
              <div style={{ fontSize: '2rem', marginBottom: '0.5rem' }}>🌱</div>
              <div className="font-semibold text-sm mb-1">No Scans Performed Yet</div>
              <p className="text-xs text-muted mb-4">Upload a crop leaf photo to get instant diagnostic & yield loss results.</p>
              <button onClick={() => navigate('/scan')} className="btn btn-primary btn-sm">Start Your First Scan</button>
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
              {history.slice(0, 4).map((s) => (
                <div
                  key={s.scan_id || s.id}
                  onClick={() => navigate(`/results/${s.scan_id || s.id}`)}
                  style={{
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'space-between',
                    padding: '0.75rem 1rem',
                    background: 'var(--color-surface-2)',
                    borderRadius: '10px',
                    border: '1px solid var(--color-border)',
                    cursor: 'pointer',
                    transition: 'var(--transition)',
                  }}
                >
                  <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                    <div style={{ width: '32px', height: '32px', borderRadius: '50%', background: 'rgba(74,222,128,0.15)', color: 'var(--color-primary)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                      <Leaf size={16} />
                    </div>
                    <div>
                      <div className="font-semibold text-xs" style={{ color: 'var(--color-text)' }}>{s.disease_name || 'Healthy Leaf'}</div>
                      <div className="text-xs text-muted">{new Date(s.created_at).toLocaleDateString('en-IN')}</div>
                    </div>
                  </div>
                  <div style={{ textAlign: 'right' }}>
                    <div className="font-semibold text-xs" style={{ color: 'var(--color-primary)' }}>{s.severity_pct ? `${s.severity_pct.toFixed(1)}%` : '0%'}</div>
                    <div className="text-xs text-muted" style={{ textTransform: 'capitalize' }}>{s.severity_level || 'none'}</div>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Quick Decision Actions & Advisory Note */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
          <div className="card" style={{ padding: '1.5rem', background: 'var(--color-surface)', border: '1px solid var(--color-border)', borderRadius: 'var(--radius-lg)' }}>
            <div className="font-semibold text-sm mb-3">⚡ Quick Actions</div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
              <button onClick={() => navigate('/insights')} className="btn btn-secondary w-full" style={{ justifyContent: 'space-between' }}>
                <span>🗺️ View Regional Outbreak Heatmap</span>
                <ChevronRight size={16} />
              </button>
              <button onClick={() => navigate('/history')} className="btn btn-secondary w-full" style={{ justifyContent: 'space-between' }}>
                <span>📜 View Farm Scan History</span>
                <ChevronRight size={16} />
              </button>
              <button onClick={() => navigate('/profile')} className="btn btn-secondary w-full" style={{ justifyContent: 'space-between' }}>
                <span>⚙️ Update Plot Location & Preferences</span>
                <ChevronRight size={16} />
              </button>
            </div>
          </div>

          <div className="verification-banner" style={{ background: 'var(--color-surface-2)', border: '1px solid var(--color-border)', margin: 0 }}>
            <div className="flex items-center gap-2 mb-1">
              <Shield size={16} color="var(--color-primary)" />
              <span className="font-semibold text-xs" style={{ color: 'var(--color-primary)' }}>Vendor-Neutral Decision Support</span>
            </div>
            <div className="text-xs text-secondary" style={{ lineHeight: 1.5 }}>
              Agronex AI provides decision support grounded strictly in official ICAR and FAO research guidelines. We do not sell chemical pesticides or accept brand sponsorships.
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
