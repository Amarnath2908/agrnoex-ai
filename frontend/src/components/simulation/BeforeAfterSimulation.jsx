import { AlertCircle, CheckCircle, TrendingDown, ArrowRight, ShieldCheck } from 'lucide-react'

export default function BeforeAfterSimulation({ diseaseName = 'Tomato Late Blight', acres = 2 }) {
  const delayedLoss = 38.5
  const proactiveLoss = 6.2
  const delayedFinancial = Math.round(acres * 15400)
  const proactiveFinancial = Math.round(acres * 2480)
  const netSavings = delayedFinancial - proactiveFinancial

  return (
    <div className="card my-6" style={{ background: 'linear-gradient(135deg, #092e15 0%, #0d3d19 100%)', border: '1px solid var(--color-border-strong)', borderRadius: 'var(--radius-xl)', padding: '2rem' }}>
      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', marginBottom: '1.5rem', flexWrap: 'wrap', gap: '10px' }}>
        <div>
          <div className="badge badge-green mb-2">⚡ Economic Impact Simulator</div>
          <h2 style={{ fontSize: '1.4rem', fontWeight: 700 }}>Before vs. After AgriGuard AI Action Simulation</h2>
          <p className="text-secondary text-sm">Real-world monetary comparison: Delayed reaction vs. Proactive 14-day forecast action</p>
        </div>
        <div style={{ background: 'rgba(74,222,128,0.15)', border: '1px solid var(--color-primary)', padding: '8px 16px', borderRadius: '12px', textAlign: 'right' }}>
          <div className="text-xs text-muted">Net Yield Savings</div>
          <div style={{ fontSize: '1.25rem', fontWeight: 800, color: 'var(--color-primary)' }}>+₹{netSavings.toLocaleString('en-IN')}</div>
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: '1.5rem' }}>
        {/* Without AgriGuard */}
        <div style={{ background: 'rgba(239,68,68,0.08)', border: '1px solid rgba(239,68,68,0.3)', borderRadius: 'var(--radius-lg)', padding: '1.25rem' }}>
          <div className="flex items-center gap-2 mb-3" style={{ color: '#ef4444', fontWeight: 700, fontSize: '1rem' }}>
            <AlertCircle size={18} /> Without AgriGuard (Conventional Reaction)
          </div>
          <div style={{ fontSize: '13px', color: 'var(--color-text-secondary)', lineHeight: 1.6, marginBottom: '1rem' }}>
            • <strong>Day 0:</strong> Fungal spores infect leaves (latent, unnoted).<br />
            • <strong>Day 7:</strong> Visible leaf spots noticed by eye (severity &gt; 35%).<br />
            • <strong>Day 10:</strong> Emergency chemical treatment applied late.
          </div>
          <div style={{ borderTop: '1px solid rgba(239,68,68,0.2)', paddingTop: '10px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <div>
              <div className="text-xs text-muted">Yield Loss</div>
              <div style={{ fontWeight: 800, fontSize: '1.2rem', color: '#ef4444' }}>{delayedLoss}%</div>
            </div>
            <div style={{ textAlign: 'right' }}>
              <div className="text-xs text-muted">Estimated Cost</div>
              <div style={{ fontWeight: 800, fontSize: '1.2rem', color: '#ef4444' }}>₹{delayedFinancial.toLocaleString('en-IN')}</div>
            </div>
          </div>
        </div>

        {/* With AgriGuard AI */}
        <div style={{ background: 'rgba(74,222,128,0.08)', border: '1px solid var(--color-border-strong)', borderRadius: 'var(--radius-lg)', padding: '1.25rem' }}>
          <div className="flex items-center gap-2 mb-3" style={{ color: 'var(--color-primary)', fontWeight: 700, fontSize: '1rem' }}>
            <ShieldCheck size={18} /> With AgriGuard AI (Proactive Forecasting)
          </div>
          <div style={{ fontSize: '13px', color: 'var(--color-text-secondary)', lineHeight: 1.6, marginBottom: '1rem' }}>
            • <strong>Day 0:</strong> Scan uploaded ➔ 14-day LSTM forecast detects spike.<br />
            • <strong>Day 2:</strong> Targeted bio-fungicide & canopy pruning applied.<br />
            • <strong>Day 14:</strong> Spore propagation halted at minimal surface area.
          </div>
          <div style={{ borderTop: '1px solid rgba(74,222,128,0.2)', paddingTop: '10px', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <div>
              <div className="text-xs text-muted">Yield Loss</div>
              <div style={{ fontWeight: 800, fontSize: '1.2rem', color: 'var(--color-primary)' }}>{proactiveLoss}%</div>
            </div>
            <div style={{ textAlign: 'right' }}>
              <div className="text-xs text-muted">Estimated Cost</div>
              <div style={{ fontWeight: 800, fontSize: '1.2rem', color: 'var(--color-primary)' }}>₹{proactiveFinancial.toLocaleString('en-IN')}</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}
