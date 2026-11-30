import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { useAuthStore } from '../store'
import api from '../services/api'
import toast from 'react-hot-toast'
import { Leaf, Eye, EyeOff, ArrowRight, Shield, Mic, BarChart3 } from 'lucide-react'

const FEATURES = [
  { icon: Shield, title: 'Validated Diagnosis', desc: 'CLIP + Autoencoder gatekeeper rejects non-leaf images' },
  { icon: BarChart3, title: 'Predictive Spread', desc: 'LSTM forecasts disease progression 14 days ahead' },
  { icon: Mic, title: 'Voice in Your Language', desc: 'Results spoken aloud in 10 Indian regional languages' },
]

export default function Onboarding({ mode = 'login' }) {
  const [isLogin, setIsLogin] = useState(mode === 'login')
  const [loading, setLoading] = useState(false)
  const [showPass, setShowPass] = useState(false)
  const [form, setForm] = useState({
    name: '', email: '', password: '', phone: '', district: '', state: '',
    preferred_language: 'en', consent_given: false,
  })
  const { login, isAuthenticated } = useAuthStore()
  const navigate = useNavigate()

  useEffect(() => {
    if (isAuthenticated) {
      navigate('/scan', { replace: true })
    }
  }, [isAuthenticated, navigate])

  useEffect(() => {
    setIsLogin(mode === 'login')
  }, [mode])

  const handleChange = (e) => {
    const { name, value, type, checked } = e.target
    setForm((prev) => ({ ...prev, [name]: type === 'checkbox' ? checked : value }))
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!isLogin && !form.consent_given) {
      toast.error('Please accept the data usage consent to continue.')
      return
    }
    setLoading(true)
    try {
      const cleanEmail = (form.email || '').trim().toLowerCase()
      let res
      if (isLogin) {
        res = await api.auth.login({ email: cleanEmail, password: form.password })
      } else {
        try {
          res = await api.auth.register({ ...form, email: cleanEmail })
        } catch (regErr) {
          if (regErr.response?.data?.detail?.toLowerCase().includes('already registered')) {
            res = await api.auth.login({ email: cleanEmail, password: form.password })
          } else {
            throw regErr
          }
        }
      }
      const { access_token, farmer_id, name, preferred_language } = res.data
      login(access_token, { id: farmer_id, name, email: cleanEmail, preferred_language, phone: form.phone || '+919518948695' })
      toast.success(`Welcome back${name ? ', ' + name : ''}!`)
      navigate('/scan')
    } catch (err) {
      toast.error(err.response?.data?.detail || 'Incorrect email or password.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div style={{ minHeight: '100dvh', display: 'flex' }}>
      {/* Left panel — branding */}
      <div style={{
        flex: 1, background: 'linear-gradient(160deg, #0a1a0c 0%, #0d2011 40%, #081408 100%)',
        padding: '3rem', display: 'flex', flexDirection: 'column', justifyContent: 'space-between',
        position: 'relative', overflow: 'hidden',
      }} className="hide-mobile">
        {/* Background decoration */}
        <div style={{
          position: 'absolute', inset: 0, opacity: 0.05,
          backgroundImage: 'radial-gradient(circle at 30% 50%, #4ade80 0%, transparent 60%)',
        }} />
        <div style={{
          position: 'absolute', top: -100, right: -100, width: 400, height: 400,
          borderRadius: '50%', background: 'radial-gradient(circle, rgba(74,222,128,0.06) 0%, transparent 70%)',
        }} />

        <div>
          <div className="flex items-center gap-3 animate-fade-in">
            <div style={{
              width: 48, height: 48, borderRadius: 12,
              background: 'linear-gradient(135deg, #4ade80, #166534)',
              display: 'flex', alignItems: 'center', justifyContent: 'center',
              boxShadow: '0 4px 20px rgba(74,222,128,0.4)'
            }}>
              <Leaf size={24} color="#0d1a0f" />
            </div>
            <span className="font-display font-bold text-xl text-primary">AgriGuard AI</span>
          </div>

          <div style={{ marginTop: '4rem' }} className="animate-fade-in delay-100">
            <h1 style={{ fontSize: '2.5rem', lineHeight: 1.15, color: 'var(--color-text)', marginBottom: '1rem' }}>
              Crop health intelligence<br />
              <span style={{ color: 'var(--color-primary)' }}>that speaks your language</span>
            </h1>
            <p style={{ color: 'var(--color-text-secondary)', lineHeight: 1.7, maxWidth: 420 }}>
              AgriGuard doesn't just diagnose — it predicts what happens if you do nothing,
              remembers your farm's history, and tells you what to do in your own language.
            </p>
          </div>

          <div style={{ marginTop: '3rem', display: 'flex', flexDirection: 'column', gap: '1.25rem' }}>
            {FEATURES.map(({ icon: Icon, title, desc }, i) => (
              <div key={title} className={`flex items-center gap-4 animate-fade-in delay-${(i + 2) * 100}`}>
                <div style={{
                  width: 40, height: 40, borderRadius: 10,
                  background: 'var(--color-primary-glow)',
                  border: '1px solid var(--color-border-strong)',
                  display: 'flex', alignItems: 'center', justifyContent: 'center',
                  flexShrink: 0,
                }}>
                  <Icon size={18} color="var(--color-primary)" />
                </div>
                <div>
                  <div className="font-semibold text-sm" style={{ color: 'var(--color-text)' }}>{title}</div>
                  <div className="text-xs text-muted">{desc}</div>
                </div>
              </div>
            ))}
          </div>
        </div>

        <div className="text-xs text-muted">
          We store scan history to track your farm's health over time.<br />
          Your data is not shared with other farmers.
        </div>
      </div>

      {/* Right panel — auth form */}
      <div style={{
        width: '100%', maxWidth: 480,
        background: 'var(--color-surface)',
        display: 'flex', flexDirection: 'column', justifyContent: 'center',
        padding: '2.5rem 2rem',
        borderLeft: '1px solid var(--color-border)',
      }}>
        <div className="animate-scale-in">
          {/* Mobile logo */}
          <div className="flex items-center gap-2 mb-6" style={{ display: 'none' }}>
            <Leaf size={20} color="var(--color-primary)" />
            <span className="font-display font-bold text-primary">AgriGuard AI</span>
          </div>

          <h2 style={{ fontSize: '1.75rem', marginBottom: '0.5rem' }}>
            {isLogin ? 'Welcome back' : 'Create account'}
          </h2>
          <p className="text-muted text-sm mb-6">
            {isLogin ? 'Sign in to your farm dashboard' : 'Join thousands of farmers using AI-powered crop advisory'}
          </p>

          <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
            {!isLogin && (
              <>
                <div className="form-group">
                  <label className="label">Full Name</label>
                  <input
                    className="input" name="name" value={form.name}
                    onChange={handleChange} required placeholder="Your name"
                  />
                </div>
                <div className="form-group">
                  <label className="label" style={{ color: '#4ade80', fontWeight: 700 }}>
                    📱 WhatsApp Mobile Number (Required for Instant Alerts)
                  </label>
                  <input
                    className="input" name="phone" value={form.phone}
                    onChange={handleChange} required placeholder="+919876543210"
                    style={{ borderColor: 'rgba(74,222,128,0.4)', background: 'rgba(74,222,128,0.04)' }}
                  />
                </div>
              </>
            )}

            <div className="form-group">
              <label className="label">Email Address</label>
              <input
                className="input" type="email" name="email" value={form.email}
                onChange={handleChange} required placeholder="your@email.com"
              />
            </div>

            <div className="form-group">
              <label className="label">Password</label>
              <div style={{ position: 'relative' }}>
                <input
                  className="input" type={showPass ? 'text' : 'password'} name="password"
                  value={form.password} onChange={handleChange} required
                  placeholder="Min. 6 characters" style={{ paddingRight: '2.75rem' }}
                />
                <button
                  type="button" onClick={() => setShowPass(!showPass)}
                  style={{ position: 'absolute', right: '0.75rem', top: '50%', transform: 'translateY(-50%)', color: 'var(--color-text-muted)' }}
                >
                  {showPass ? <EyeOff size={16} /> : <Eye size={16} />}
                </button>
              </div>
            </div>

            {!isLogin && (
              <>
                <div className="grid-2">
                  <div className="form-group">
                    <label className="label">District (optional)</label>
                    <input className="input" name="district" value={form.district}
                      onChange={handleChange} placeholder="e.g. Nashik" />
                  </div>
                  <div className="form-group">
                    <label className="label">State (optional)</label>
                    <input className="input" name="state" value={form.state}
                      onChange={handleChange} placeholder="e.g. Maharashtra" />
                  </div>
                </div>

                <div style={{
                  padding: '0.875rem 1rem',
                  background: 'rgba(74,222,128,0.06)',
                  border: '1px solid var(--color-border)',
                  borderRadius: 'var(--radius)',
                  fontSize: '0.8rem',
                  color: 'var(--color-text-secondary)',
                  lineHeight: 1.6,
                }}>
                  <label style={{ display: 'flex', gap: '0.75rem', cursor: 'pointer', alignItems: 'flex-start' }}>
                    <input
                      type="checkbox" name="consent_given" checked={form.consent_given}
                      onChange={handleChange}
                      style={{ width: 16, height: 16, marginTop: 2, accentColor: 'var(--color-primary)', flexShrink: 0 }}
                    />
                    <span>
                      I understand that AgriGuard stores my scan history and approximate location
                      to track my farm's health over time. This data is not shared with other farmers,
                      and aggregated data is anonymised before appearing in the regional heatmap.
                    </span>
                  </label>
                </div>
              </>
            )}

            <button
              type="submit"
              className="btn btn-primary btn-lg w-full"
              disabled={loading}
              style={{ marginTop: '0.5rem' }}
            >
              {loading ? (
                <div className="animate-spin" style={{ width: 18, height: 18, border: '2px solid #0d1a0f', borderTopColor: 'transparent', borderRadius: '50%' }} />
              ) : (
                <>
                  {isLogin ? 'Sign In' : 'Create Account'}
                  <ArrowRight size={18} />
                </>
              )}
            </button>
          </form>

          <div style={{ marginTop: '1.5rem', textAlign: 'center' }}>
            <button
              type="button"
              onClick={() => {
                const nextMode = isLogin ? '/register' : '/login'
                navigate(nextMode)
              }}
              className="btn btn-ghost"
              style={{ fontSize: '0.875rem', color: 'var(--color-text-secondary)' }}
            >
              {isLogin ? "Don't have an account? " : 'Already registered? '}
              <span style={{ color: 'var(--color-primary)', fontWeight: 600 }}>
                {isLogin ? 'Sign up' : 'Sign in'}
              </span>
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}
