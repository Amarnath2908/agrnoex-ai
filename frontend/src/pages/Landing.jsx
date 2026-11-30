import { useNavigate } from 'react-router-dom'
import { useAuthStore } from '../store'
import toast from 'react-hot-toast'
import { Leaf, Shield, TrendingUp, Volume2, MapPin, ArrowRight, AlertCircle, CheckCircle2, Sparkles, PhoneCall, Award } from 'lucide-react'

export default function Landing() {
  const navigate = useNavigate()
  const isAuthenticated = useAuthStore((s) => s.isAuthenticated)

  const handleStartScan = () => {
    if (isAuthenticated) {
      navigate('/scan')
    } else {
      toast.success('Welcome! Please sign in or register to run AI crop scans.')
      navigate('/login')
    }
  }

  return (
    <div style={{ background: '#07120a', color: '#f0fdf4', minHeight: '100vh', fontFamily: 'Inter, sans-serif', lineHeight: 1.6 }}>
      {/* Header Bar */}
      <header
        style={{
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          padding: '1.25rem 2.5rem',
          borderBottom: '1px solid rgba(74,222,128,0.12)',
          background: 'rgba(7,18,10,0.9)',
          backdropFilter: 'blur(12px)',
          position: 'sticky',
          top: 0,
          zIndex: 100,
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
          <div style={{ width: '34px', height: '34px', borderRadius: '8px', background: 'linear-gradient(135deg, #4ade80, #10b981)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
            <Leaf size={18} color="#052e16" />
          </div>
          <span style={{ fontWeight: 800, fontSize: '1.2rem', color: '#4ade80', fontFamily: 'Outfit, sans-serif', letterSpacing: '-0.01em' }}>Agronex AI</span>
        </div>

        <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
          {isAuthenticated ? (
            <button onClick={() => navigate('/scan')} style={{ background: 'linear-gradient(135deg, #4ade80, #10b981)', color: '#052e16', fontWeight: 700, fontSize: '0.875rem', padding: '10px 20px', borderRadius: '9999px', boxShadow: '0 4px 14px rgba(74,222,128,0.25)', border: 'none', cursor: 'pointer' }}>
              Open Dashboard <ArrowRight size={15} style={{ display: 'inline', marginLeft: 4 }} />
            </button>
          ) : (
            <>
              <button onClick={() => navigate('/login')} style={{ color: '#86efac', fontWeight: 600, fontSize: '0.9rem', padding: '8px 16px', background: 'transparent', border: 'none', cursor: 'pointer' }}>
                Sign In
              </button>
              <button onClick={handleStartScan} style={{ background: 'linear-gradient(135deg, #4ade80, #10b981)', color: '#052e16', fontWeight: 700, fontSize: '0.875rem', padding: '10px 20px', borderRadius: '9999px', boxShadow: '0 4px 14px rgba(74,222,128,0.25)', border: 'none', cursor: 'pointer' }}>
                Start Free Scan <ArrowRight size={15} style={{ display: 'inline', marginLeft: 4 }} />
              </button>
            </>
          )}
        </div>
      </header>

      {/* Centered Hero Header */}
      <section style={{ padding: '4.5rem 1.5rem 3.5rem 1.5rem', maxWidth: '900px', margin: '0 auto', textAlign: 'center' }}>
        <div style={{ display: 'inline-flex', alignItems: 'center', gap: '8px', background: 'rgba(74,222,128,0.08)', border: '1px solid rgba(74,222,128,0.2)', padding: '6px 16px', borderRadius: '9999px', color: '#4ade80', fontSize: '0.85rem', fontWeight: 600, marginBottom: '1.5rem' }}>
          🌾 Kisan Ki Raksha, Phasal Ki Suraksha
        </div>

        {/* Centered Project Name */}
        <h1 style={{ fontSize: 'clamp(2.5rem, 5vw, 4rem)', fontWeight: 800, fontFamily: 'Outfit, sans-serif', letterSpacing: '-0.02em', color: '#ffffff', marginBottom: '1.25rem' }}>
          Agronex AI
        </h1>

        {/* Heart-Touching Tagline */}
        <p style={{ fontSize: 'clamp(1.2rem, 2.5vw, 1.6rem)', fontWeight: 600, color: '#4ade80', lineHeight: 1.4, marginBottom: '1.25rem', fontFamily: 'Outfit, sans-serif' }}>
          "Protecting the hands that feed our nation — every leaf tells a story, we help you save its harvest."
        </p>

        <p style={{ color: 'rgba(134,239,172,0.8)', fontSize: '1.05rem', lineHeight: 1.7, maxWidth: '720px', margin: '0 auto 2.5rem' }}>
          A vendor-neutral decision intelligence platform built for India's smallholder farmers. Combining computer vision, satellite weather, 14-day disease forecasting, and spoken regional voice guidance.
        </p>

        <div style={{ display: 'flex', gap: '1rem', justifyContent: 'center', flexWrap: 'wrap' }}>
          <button onClick={handleStartScan} style={{ background: 'linear-gradient(135deg, #4ade80, #10b981)', color: '#052e16', fontWeight: 800, fontSize: '1rem', padding: '14px 28px', borderRadius: '9999px', boxShadow: '0 8px 20px rgba(74,222,128,0.3)', border: 'none', cursor: 'pointer', display: 'flex', alignItems: 'center', gap: '8px' }}>
            <Leaf size={18} /> Analyze Your Crop Leaf <ArrowRight size={16} />
          </button>
          <button onClick={() => navigate('/login')} style={{ background: 'rgba(255,255,255,0.04)', color: '#f0fdf4', border: '1px solid rgba(74,222,128,0.25)', fontWeight: 600, fontSize: '1rem', padding: '14px 28px', borderRadius: '9999px', cursor: 'pointer' }}>
            Explore Platform Demo
          </button>
        </div>
      </section>

      {/* Scroll Narrative Section 1: The Hidden Threat */}
      <section style={{ padding: '4rem 1.5rem', background: '#0b1c10', borderTop: '1px solid rgba(56,161,78,0.12)', borderBottom: '1px solid rgba(56,161,78,0.12)' }}>
        <div style={{ maxWidth: '1100px', margin: '0 auto', display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: '3rem', alignItems: 'center' }}>
          <div>
            <div style={{ color: '#fbbf24', fontWeight: 700, fontSize: '0.85rem', textTransform: 'uppercase', letterSpacing: '0.08em', marginBottom: '0.5rem' }}>The Hidden Reality</div>
            <h2 style={{ fontSize: '2.1rem', fontFamily: 'Outfit, sans-serif', color: '#ffffff', marginBottom: '1rem', lineHeight: 1.3 }}>
              When disease strikes a leaf, hours matter — not days.
            </h2>
            <p style={{ color: 'rgba(134,239,172,0.85)', fontSize: '1rem', marginBottom: '1.25rem', lineHeight: 1.7 }}>
              Across India, over ₹50,000 Crore in agricultural produce is destroyed annually because fungal and bacterial infections are noticed only after visible damage spreads across the field.
            </p>
            <p style={{ color: 'rgba(134,239,172,0.7)', fontSize: '0.95rem', lineHeight: 1.7 }}>
              Conventional commercial apps recommend expensive chemical sprays to generate ad sales. Agronex AI provides honest, research-grounded guidance to protect crops early without commercial chemical bias.
            </p>
          </div>

          <div style={{ borderRadius: '20px', overflow: 'hidden', border: '1px solid rgba(74,222,128,0.2)', boxShadow: '0 20px 40px rgba(0,0,0,0.5)' }}>
            <img src="/healthy_vs_diseased_leaf.png" alt="Indian farmer holding crop leaf" style={{ width: '100%', height: '360px', objectFit: 'cover' }} />
          </div>
        </div>
      </section>

      {/* Scroll Narrative Section 2: Our AI Solution */}
      <section style={{ padding: '4rem 1.5rem', maxWidth: '1100px', margin: '0 auto' }}>
        <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(320px, 1fr))', gap: '3rem', alignItems: 'center' }}>
          <div style={{ order: 2, borderRadius: '20px', overflow: 'hidden', border: '1px solid rgba(74,222,128,0.2)', boxShadow: '0 20px 40px rgba(0,0,0,0.5)' }}>
            <img src="/ai_crop_scanner_field.png" alt="AI crop leaf scanner" style={{ width: '100%', height: '360px', objectFit: 'cover' }} />
          </div>

          <div style={{ order: 1 }}>
            <div style={{ color: '#4ade80', fontWeight: 700, fontSize: '0.85rem', textTransform: 'uppercase', letterSpacing: '0.08em', marginBottom: '0.5rem' }}>Our Grounded Technology</div>
            <h2 style={{ fontSize: '2.1rem', fontFamily: 'Outfit, sans-serif', color: '#ffffff', marginBottom: '1rem', lineHeight: 1.3 }}>
              Computer Vision Meets Satellite Microclimate Forecasting
            </h2>
            
            <div style={{ display: 'flex', flexDirection: 'column', gap: '1.25rem', marginTop: '1.5rem' }}>
              <div style={{ display: 'flex', gap: '12px' }}>
                <div style={{ width: '32px', height: '32px', borderRadius: '8px', background: 'rgba(74,222,128,0.15)', color: '#4ade80', display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0, fontWeight: 700 }}>1</div>
                <div>
                  <div style={{ fontWeight: 700, color: '#ffffff', fontSize: '1rem' }}>UNet Pixel Damage Measurement</div>
                  <div style={{ fontSize: '0.875rem', color: 'rgba(134,239,172,0.7)', marginTop: '2px' }}>Measures exact leaf surface area affected (e.g. 18.4%) rather than outputting a generic text guess.</div>
                </div>
              </div>

              <div style={{ display: 'flex', gap: '12px' }}>
                <div style={{ width: '32px', height: '32px', borderRadius: '8px', background: 'rgba(74,222,128,0.15)', color: '#4ade80', display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0, fontWeight: 700 }}>2</div>
                <div>
                  <div style={{ fontWeight: 700, color: '#ffffff', fontSize: '1rem' }}>NASA Microclimate & Soil Fusion</div>
                  <div style={{ fontSize: '0.875rem', color: 'rgba(134,239,172,0.7)', marginTop: '2px' }}>Integrates local temperature, humidity spikes, precipitation, and soil pH for your plot.</div>
                </div>
              </div>

              <div style={{ display: 'flex', gap: '12px' }}>
                <div style={{ width: '32px', height: '32px', borderRadius: '8px', background: 'rgba(74,222,128,0.15)', color: '#4ade80', display: 'flex', alignItems: 'center', justifyContent: 'center', flexShrink: 0, fontWeight: 700 }}>3</div>
                <div>
                  <div style={{ fontWeight: 700, color: '#ffffff', fontSize: '1rem' }}>14-Day LSTM Spread Forecasting</div>
                  <div style={{ fontSize: '0.875rem', color: 'rgba(134,239,172,0.7)', marginTop: '2px' }}>Models 14-day disease propagation trajectories so you can take action before damage becomes critical.</div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Scroll Narrative Section 3: Native Voice & KVK Extension */}
      <section style={{ padding: '4rem 1.5rem', background: '#0b1c10', borderTop: '1px solid rgba(56,161,78,0.12)' }}>
        <div style={{ maxWidth: '1000px', margin: '0 auto', textAlign: 'center' }}>
          <div style={{ color: '#4ade80', fontWeight: 700, fontSize: '0.85rem', textTransform: 'uppercase', letterSpacing: '0.08em', marginBottom: '0.5rem' }}>Designed for Every Indian Farmer</div>
          <h2 style={{ fontSize: '2.1rem', fontFamily: 'Outfit, sans-serif', color: '#ffffff', marginBottom: '1rem' }}>
            Voice-First Regional Guidance & KVK Scientist Integration
          </h2>
          <p style={{ color: 'rgba(134,239,172,0.85)', fontSize: '1.05rem', maxWidth: '750px', margin: '0 auto 2.5rem', lineHeight: 1.7 }}>
            Technology should never be limited by language or literacy. Farmers can speak their questions in Telugu, Hindi, or Tamil, hear spoken audio advice back in their native language, or connect directly with local Krishi Vigyan Kendra (KVK) agricultural scientists.
          </p>

          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(260px, 1fr))', gap: '1.5rem', textAlign: 'left' }}>
            <div style={{ background: 'rgba(17,31,20,0.8)', border: '1px solid rgba(56,161,78,0.2)', padding: '1.75rem', borderRadius: '16px' }}>
              <div style={{ fontSize: '2rem', marginBottom: '0.75rem' }}>🗣️</div>
              <div style={{ fontWeight: 700, fontSize: '1.1rem', color: '#ffffff', marginBottom: '0.5rem' }}>Sarvam Regional Voice</div>
              <div style={{ fontSize: '0.875rem', color: 'rgba(134,239,172,0.7)', lineHeight: 1.6 }}>Natural spoken audio advisories in Telugu (తెలుగు), Hindi, Tamil, and 7 more Indian languages.</div>
            </div>

            <div style={{ background: 'rgba(17,31,20,0.8)', border: '1px solid rgba(56,161,78,0.2)', padding: '1.75rem', borderRadius: '16px' }}>
              <div style={{ fontSize: '2rem', marginBottom: '0.75rem' }}>👨‍🔬</div>
              <div style={{ fontWeight: 700, fontSize: '1.1rem', color: '#ffffff', marginBottom: '0.5rem' }}>KVK Scientist Dispatch</div>
              <div style={{ fontSize: '0.875rem', color: 'rgba(134,239,172,0.7)', lineHeight: 1.6 }}>Direct 1-click fallback dispatching scan data to regional agricultural extension scientists.</div>
            </div>

            <div style={{ background: 'rgba(17,31,20,0.8)', border: '1px solid rgba(56,161,78,0.2)', padding: '1.75rem', borderRadius: '16px' }}>
              <div style={{ fontSize: '2rem', marginBottom: '0.75rem' }}>📡</div>
              <div style={{ fontWeight: 700, fontSize: '1.1rem', color: '#ffffff', marginBottom: '0.5rem' }}>Epidemiological Surveillance</div>
              <div style={{ fontSize: '0.875rem', color: 'rgba(134,239,172,0.7)', lineHeight: 1.6 }}>Anonymized district-level disease tracking heatmap with ±11km privacy truncation.</div>
            </div>
          </div>
        </div>
      </section>

      {/* Start CTA */}
      <section style={{ padding: '4rem 1.5rem', textAlign: 'center' }}>
        <div style={{ maxWidth: '800px', margin: '0 auto', background: 'linear-gradient(135deg, #064e3b 0%, #047857 100%)', padding: '3.5rem 2rem', borderRadius: '24px', boxShadow: '0 20px 40px rgba(0,0,0,0.4)' }}>
          <h2 style={{ fontSize: '2rem', fontFamily: 'Outfit, sans-serif', color: '#ffffff', marginBottom: '0.75rem' }}>Ready to Safeguard Your Crop Harvest?</h2>
          <p style={{ color: 'rgba(255,255,255,0.85)', fontSize: '1.05rem', marginBottom: '2rem', maxWidth: '600px', margin: '0 auto 2rem' }}>
            Perform an instant leaf analysis, view UNet damage segmentation, and hear regional spoken advice today.
          </p>
          <button onClick={handleStartScan} style={{ background: '#ffffff', color: '#047857', fontWeight: 800, fontSize: '1rem', padding: '14px 32px', borderRadius: '9999px', boxShadow: '0 8px 20px rgba(0,0,0,0.2)', border: 'none', cursor: 'pointer' }}>
            Start a Crop Scan Now
          </button>
        </div>
      </section>

      {/* Subtle Footer */}
      <footer style={{ borderTop: '1px solid rgba(56,161,78,0.12)', padding: '2.5rem 1.5rem', textAlign: 'center', color: 'rgba(134,239,172,0.5)', fontSize: '0.85rem' }}>
        <div style={{ fontWeight: 700, color: '#4ade80', fontSize: '1.1rem', marginBottom: '0.25rem', fontFamily: 'Outfit, sans-serif' }}>Agronex AI</div>
        <p style={{ margin: 0 }}>Predictive Crop Health & Yield Protection Platform • Built for Indian Agriculture</p>
      </footer>
    </div>
  )
}
