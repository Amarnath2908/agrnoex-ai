import { useState, useEffect } from 'react'
import { NavLink, useNavigate, useLocation } from 'react-router-dom'
import { useAuthStore, useUIStore } from '../../store'
import {
  LayoutDashboard, Scan, History, Globe, User, LogOut,
  Bell, Menu, X, Leaf, ChevronRight, Settings, Sun, Moon
} from 'lucide-react'

const navItems = [
  { to: '/dashboard', icon: LayoutDashboard, label: 'Dashboard' },
  { to: '/scan', icon: Scan, label: 'New Scan' },
  { to: '/history', icon: History, label: 'Farm History' },
  { to: '/insights', icon: Globe, label: 'Regional Insights' },
  { to: '/profile', icon: User, label: 'Profile' },
]

function Sidebar() {
  const { farmer, logout } = useAuthStore()
  const { sidebarOpen, setSidebarOpen, sidebarCollapsed } = useUIStore()
  const navigate = useNavigate()

  const handleLogout = () => {
    logout()
    navigate('/login')
  }

  return (
    <aside className={`sidebar ${sidebarOpen ? 'open' : ''} ${sidebarCollapsed ? 'collapsed' : ''}`}>
      {/* Logo */}
      <div style={{ padding: '1.5rem', borderBottom: '1px solid var(--color-border)' }}>
        <div className="flex items-center gap-3">
          <div style={{
            width: 40, height: 40, borderRadius: 10,
            background: 'linear-gradient(135deg, #4ade80, #10b981)',
            display: 'flex', alignItems: 'center', justifyContent: 'center',
            boxShadow: '0 4px 12px rgba(74, 222, 128, 0.2)',
          }}>
            <Leaf size={20} color="#0d1a0f" />
          </div>
          <div>
            <div className="font-display font-bold" style={{ fontSize: '1.15rem', color: 'var(--color-primary)', letterSpacing: '-0.01em' }}>Agronex AI</div>
            <div className="text-xs text-muted">Predictive Crop Intelligence</div>
          </div>
        </div>
      </div>

      {/* Farmer Info */}
      {farmer && (
        <div style={{ padding: '1rem 1.5rem', borderBottom: '1px solid var(--color-border)' }}>
          <div style={{
            background: 'var(--color-surface-2)',
            borderRadius: 10,
            padding: '0.75rem',
            border: '1px solid var(--color-border)',
          }}>
            <div className="font-semibold text-sm" style={{ color: 'var(--color-text)' }}>{farmer.name}</div>
            <div className="text-xs text-muted mt-1">{farmer.district || 'Location not set'}</div>
          </div>
        </div>
      )}

      {/* Nav */}
      <nav style={{ flex: 1, padding: '1rem 0.75rem', overflowY: 'auto' }}>
        {navItems.map(({ to, icon: Icon, label }) => (
          <NavLink
            key={to}
            to={to}
            end={to === '/'}
            onClick={() => setSidebarOpen(false)}
            style={({ isActive }) => ({
              display: 'flex',
              alignItems: 'center',
              gap: '0.75rem',
              padding: '0.7rem 1rem',
              borderRadius: 10,
              marginBottom: '0.25rem',
              fontSize: '0.9rem',
              fontWeight: isActive ? 600 : 400,
              color: isActive ? 'var(--color-primary)' : 'var(--color-text-secondary)',
              background: isActive ? 'var(--color-primary-glow)' : 'transparent',
              border: isActive ? '1px solid var(--color-border-strong)' : '1px solid transparent',
              transition: 'var(--transition)',
              textDecoration: 'none',
            })}
          >
            <Icon size={18} />
            <span>{label}</span>
            {to === '/scan' && (
              <span style={{
                marginLeft: 'auto',
                background: 'linear-gradient(135deg,#4ade80,#22c55e)',
                color: '#0d1a0f',
                fontSize: '0.65rem',
                fontWeight: 700,
                padding: '2px 6px',
                borderRadius: 4,
                letterSpacing: '0.05em',
              }}>NEW</span>
            )}
          </NavLink>
        ))}
      </nav>

      {/* Logout */}
      <div style={{ padding: '1rem 0.75rem', borderTop: '1px solid var(--color-border)' }}>
        <button
          onClick={handleLogout}
          className="btn btn-ghost w-full"
          style={{ justifyContent: 'flex-start', color: 'var(--color-text-muted)', fontSize: '0.875rem' }}
        >
          <LogOut size={16} /> Sign Out
        </button>
      </div>
    </aside>
  )
}

function Topbar() {
  const { toggleSidebar } = useUIStore()
  const { alertCount } = useUIStore()
  const navigate = useNavigate()
  const location = useLocation()
  const [theme, setTheme] = useState(localStorage.getItem('agronex_theme') || 'dark')

  useEffect(() => {
    document.documentElement.setAttribute('data-theme', theme)
    localStorage.setItem('agronex_theme', theme)
  }, [theme])

  const toggleTheme = () => {
    setTheme((prev) => (prev === 'dark' ? 'light' : 'dark'))
  }

  const journeySteps = [
    { num: '1', label: 'Overview', path: '/dashboard' },
    { num: '2', label: 'Scan Leaf', path: '/scan' },
    { num: '3', label: 'Report', path: '/results' },
    { num: '4', label: 'Surveillance', path: '/insights' },
  ]

  const isStepActive = (path) => {
    if (path === '/dashboard') return location.pathname === '/' || location.pathname.startsWith('/dashboard')
    return location.pathname.startsWith(path)
  }

  return (
    <header className="topbar" style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '0.75rem 1.5rem', background: 'var(--color-surface)', borderBottom: '1px solid var(--color-border)' }}>
      <div className="flex items-center gap-3">
        {/* 3-Line Sidebar Toggle Button */}
        <button
          className="btn btn-ghost btn-sm"
          onClick={toggleSidebar}
          id="menu-btn"
          style={{ display: 'flex', alignItems: 'center', gap: '4px', color: 'var(--color-text-primary)', border: '1px solid var(--color-border)', borderRadius: '8px', padding: '6px 10px' }}
          title="Toggle Sidebar Menu"
        >
          <Menu size={20} />
        </button>

        {/* Stepper Journey Navigation */}
        <div className="flex items-center gap-2 hide-mobile" style={{ overflowX: 'auto' }}>
          {journeySteps.map((step, idx) => {
            const active = isStepActive(step.path)
            return (
              <div
                key={step.path}
                onClick={() => navigate(step.path)}
                style={{
                  display: 'flex',
                  alignItems: 'center',
                  gap: '6px',
                  cursor: 'pointer',
                  padding: '4px 10px',
                  borderRadius: '9999px',
                  background: active ? 'var(--color-primary-glow)' : 'transparent',
                  border: active ? '1px solid var(--color-primary)' : '1px solid transparent',
                  transition: 'all 0.2s ease',
                }}
              >
                <span
                  style={{
                    width: '18px',
                    height: '18px',
                    borderRadius: '50%',
                    background: active ? 'var(--color-primary)' : 'var(--color-surface-2)',
                    color: active ? '#000' : 'var(--color-text-muted)',
                    fontSize: '11px',
                    fontWeight: 700,
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                  }}
                >
                  {step.num}
                </span>
                <span style={{ fontSize: '12px', fontWeight: 600, color: active ? 'var(--color-primary)' : 'var(--color-text-secondary)' }}>
                  {step.label}
                </span>
                {idx < journeySteps.length - 1 && <span style={{ fontSize: '10px', color: 'var(--color-border-strong)' }}>➔</span>}
              </div>
            )
          })}
        </div>
      </div>

      <div className="flex items-center gap-3">
        {/* Light / Dark Mode Toggle Button */}
        <button
          className="btn btn-ghost btn-sm"
          onClick={toggleTheme}
          style={{ border: '1px solid var(--color-border)', borderRadius: '8px', padding: '6px 10px', color: 'var(--color-text-primary)' }}
          title={`Switch to ${theme === 'dark' ? 'Light' : 'Dark'} Mode`}
        >
          {theme === 'dark' ? <Sun size={18} color="#fbbf24" /> : <Moon size={18} color="#60a5fa" />}
        </button>

        <button
          className="btn btn-ghost btn-sm relative"
          onClick={() => navigate('/insights')}
          style={{ position: 'relative' }}
        >
          <Bell size={18} />
          {alertCount > 0 && (
            <span style={{
              position: 'absolute', top: 4, right: 4,
              width: 8, height: 8, borderRadius: '50%',
              background: 'var(--color-primary)',
              border: '2px solid var(--color-surface)',
            }} />
          )}
        </button>

        <button
          onClick={() => navigate('/scan')}
          className="btn btn-primary btn-sm"
        >
          <Scan size={15} />
          Scan Crop
        </button>
      </div>
    </header>
  )
}

export default function AppLayout({ children }) {
  const { sidebarOpen, setSidebarOpen, sidebarCollapsed } = useUIStore()

  return (
    <div className="app-layout">
      {/* Mobile overlay */}
      {sidebarOpen && (
        <div
          onClick={() => setSidebarOpen(false)}
          style={{
            position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.6)',
            zIndex: 99, backdropFilter: 'blur(2px)',
          }}
        />
      )}

      <Sidebar />

      <div className={`main-content ${sidebarCollapsed ? 'collapsed' : ''}`}>
        <Topbar />
        <main style={{ flex: 1 }}>
          {children}
        </main>
      </div>
    </div>
  )
}
