export default function AlertBadge({ count }) {
  if (!count) return null
  return (
    <span style={{
      background: 'var(--color-primary)', color: '#0d1a0f',
      fontSize: '0.65rem', fontWeight: 700, borderRadius: '50%',
      width: 18, height: 18, display: 'inline-flex', alignItems: 'center', justifyContent: 'center',
    }}>
      {count > 9 ? '9+' : count}
    </span>
  )
}
