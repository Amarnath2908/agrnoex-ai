import { useState } from 'react'

const LANGUAGES = [
  { code: 'en', label: 'English', native: 'English' },
  { code: 'hi', label: 'Hindi', native: 'हिंदी' },
  { code: 'ta', label: 'Tamil', native: 'தமிழ்' },
  { code: 'te', label: 'Telugu', native: 'తెలుగు' },
  { code: 'kn', label: 'Kannada', native: 'ಕನ್ನಡ' },
  { code: 'mr', label: 'Marathi', native: 'मराठी' },
  { code: 'bn', label: 'Bengali', native: 'বাংলা' },
  { code: 'gu', label: 'Gujarati', native: 'ગુજરાતી' },
  { code: 'ml', label: 'Malayalam', native: 'മലയാളം' },
  { code: 'pa', label: 'Punjabi', native: 'ਪੰਜਾਬੀ' },
]

export default function LanguageSelector({ value, onChange, compact = false }) {
  const [open, setOpen] = useState(false)
  const current = LANGUAGES.find((l) => l.code === value) || LANGUAGES[0]

  return (
    <div style={{ position: 'relative' }}>
      <button
        onClick={() => setOpen(!open)}
        style={{
          display: 'flex', alignItems: 'center', gap: '0.5rem',
          padding: compact ? '0.4rem 0.75rem' : '0.6rem 1rem',
          background: 'var(--color-surface-2)',
          border: '1px solid var(--color-border)',
          borderRadius: 'var(--radius)',
          color: 'var(--color-text)',
          fontSize: '0.875rem',
          cursor: 'pointer',
          transition: 'var(--transition)',
        }}
      >
        <span style={{ fontSize: '1rem' }}>🌐</span>
        <span>{compact ? current.code.toUpperCase() : current.native}</span>
        <span style={{ color: 'var(--color-text-muted)', fontSize: '0.7rem' }}>▼</span>
      </button>

      {open && (
        <div style={{
          position: 'absolute', top: 'calc(100% + 4px)', right: 0,
          background: 'var(--color-surface)',
          border: '1px solid var(--color-border)',
          borderRadius: 'var(--radius)',
          padding: '0.5rem',
          minWidth: 160,
          zIndex: 200,
          boxShadow: 'var(--shadow-lg)',
          animation: 'scaleIn 0.15s ease',
        }}>
          {LANGUAGES.map((lang) => (
            <button
              key={lang.code}
              onClick={() => { onChange(lang.code); setOpen(false) }}
              style={{
                display: 'flex', alignItems: 'center', justifyContent: 'space-between',
                width: '100%', padding: '0.5rem 0.75rem',
                borderRadius: 8, fontSize: '0.875rem',
                color: lang.code === value ? 'var(--color-primary)' : 'var(--color-text)',
                background: lang.code === value ? 'var(--color-primary-glow)' : 'transparent',
                cursor: 'pointer', border: 'none', textAlign: 'left',
                transition: 'var(--transition)',
              }}
              onMouseEnter={(e) => { if (lang.code !== value) e.target.style.background = 'var(--color-surface-2)' }}
              onMouseLeave={(e) => { if (lang.code !== value) e.target.style.background = 'transparent' }}
            >
              <span>{lang.native}</span>
              <span style={{ fontSize: '0.7rem', color: 'var(--color-text-muted)' }}>{lang.label}</span>
            </button>
          ))}
        </div>
      )}
    </div>
  )
}
