import { useEffect, useState } from 'react'
import { useAuthStore, useUIStore } from '../store'
import api from '../services/api'
import toast from 'react-hot-toast'
import LanguageSelector from '../components/shared/LanguageSelector'
import { User, MapPin, Globe, Shield, Bell, Trash2, Save } from 'lucide-react'

export default function Profile() {
  const { farmer, updateFarmer } = useAuthStore()
  const { language, setLanguage } = useUIStore()
  const [profile, setProfile] = useState(null)
  const [loading, setLoading] = useState(true)
  const [saving, setSaving] = useState(false)
  const [form, setForm] = useState({ district: '', state: '', preferred_language: 'en' })

  useEffect(() => {
    api.auth.profile().then((res) => {
      setProfile(res.data)
      setForm({
        district: res.data.district || '',
        state: res.data.state || '',
        preferred_language: res.data.preferred_language || 'en',
      })
    }).catch(() => {
      setProfile(farmer)
      setForm({ district: farmer?.district || '', state: farmer?.state || '', preferred_language: farmer?.preferred_language || 'en' })
    }).finally(() => setLoading(false))
  }, [])

  const handleSave = async () => {
    setSaving(true)
    try {
      updateFarmer(form)
      setLanguage(form.preferred_language)
      toast.success('Profile updated successfully.')
    } catch {
      toast.error('Could not save profile.')
    } finally {
      setSaving(false) }
  }

  const data = profile || farmer

  return (
    <div className="page animate-fade-in" style={{ maxWidth: 700 }}>
      <div style={{ marginBottom: '1.5rem' }}>
        <h1 style={{ fontSize: '1.75rem', marginBottom: '0.4rem' }}>Profile</h1>
        <p className="text-secondary text-sm">Manage your farm profile and preferences</p>
      </div>

      {/* Avatar Card */}
      <div className="card mb-6" style={{ display: 'flex', alignItems: 'center', gap: '1.25rem' }}>
        <div style={{
          width: 64, height: 64, borderRadius: '50%', background: 'linear-gradient(135deg, #4ade80, #166534)',
          display: 'flex', alignItems: 'center', justifyContent: 'center',
          fontSize: '1.5rem', fontWeight: 700, color: '#0d1a0f', flexShrink: 0,
        }}>
          {data?.name?.charAt(0)?.toUpperCase() || '?'}
        </div>
        <div>
          <div className="font-bold text-lg">{data?.name}</div>
          <div className="text-sm text-muted">{data?.email}</div>
          {data?.scan_count !== undefined && (
            <div className="text-xs text-secondary mt-1">
              {data.scan_count} total scans · Member since {data?.created_at ? new Date(data.created_at).toLocaleDateString('en-IN', { month: 'long', year: 'numeric' }) : 'recently'}
            </div>
          )}
        </div>
      </div>

      {/* Settings */}
      <div className="card mb-4">
        <div className="section-title">Farm Location</div>
        <div className="grid-2">
          <div className="form-group">
            <label className="label">District</label>
            <input className="input" value={form.district} onChange={(e) => setForm(p => ({ ...p, district: e.target.value }))} placeholder="e.g. Nashik" />
          </div>
          <div className="form-group">
            <label className="label">State</label>
            <input className="input" value={form.state} onChange={(e) => setForm(p => ({ ...p, state: e.target.value }))} placeholder="e.g. Maharashtra" />
          </div>
        </div>
        <div className="text-xs text-muted mt-2" style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
          <MapPin size={10} /> Location is stored at district level only — never exact GPS
        </div>
      </div>

      <div className="card mb-4">
        <div className="section-title">Language Preference</div>
        <div className="text-sm text-secondary mb-3">Results, advisories, and voice output will default to this language</div>
        <LanguageSelector value={form.preferred_language} onChange={(l) => setForm(p => ({ ...p, preferred_language: l }))} />
      </div>

      <div className="card mb-6" style={{ border: '1px solid rgba(74,222,128,0.2)' }}>
        <div className="section-title">Privacy & Data</div>
        <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem', fontSize: '0.875rem', color: 'var(--color-text-secondary)', lineHeight: 1.7 }}>
          <div className="flex items-center gap-2">
            <Shield size={14} color="var(--color-primary)" />
            <span>Scan history is stored privately and linked to your account only</span>
          </div>
          <div className="flex items-center gap-2">
            <Globe size={14} color="var(--color-primary)" />
            <span>Regional heatmap uses anonymised, aggregated data — your exact location is never shared</span>
          </div>
          <div className="flex items-center gap-2">
            <Shield size={14} color="var(--color-primary)" />
            <span>Your data is not sold or shared with third parties</span>
          </div>
        </div>
        <div style={{ marginTop: '1rem', paddingTop: '1rem', borderTop: '1px solid var(--color-border)' }}>
          <button className="btn btn-ghost btn-sm" style={{ color: 'var(--color-text-muted)' }}>
            <Trash2 size={14} /> Request data deletion
          </button>
        </div>
      </div>

      <button onClick={handleSave} disabled={saving} className="btn btn-primary w-full">
        {saving ? <div className="animate-spin" style={{ width: 16, height: 16, border: '2px solid #0d1a0f', borderTopColor: 'transparent', borderRadius: '50%' }} /> : <Save size={16} />}
        Save Changes
      </button>
    </div>
  )
}
