import { useState, useCallback, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import { useScanStore, useUIStore, useAuthStore } from '../store'
import api from '../services/api'
import toast from 'react-hot-toast'
import { useDropzone } from 'react-dropzone'
import { Upload, Camera, MapPin, Mic, MicOff, Leaf, AlertCircle, ChevronRight, X } from 'lucide-react'
import LanguageSelector from '../components/shared/LanguageSelector'

const STAGES = [
  { label: 'Validating image', emoji: '🔍' },
  { label: 'Analyzing affected area', emoji: '🔬' },
  { label: 'Identifying disease', emoji: '🧬' },
  { label: 'Fetching plot data', emoji: '🌍' },
  { label: 'Forecasting spread', emoji: '📈' },
  { label: 'Estimating yield impact', emoji: '🌾' },
  { label: 'Computing risk score', emoji: '⚙️' },
  { label: 'Generating advisory', emoji: '📋' },
  { label: 'Generating voice summary', emoji: '🎙️' },
  { label: 'Complete', emoji: '✅' },
]

export default function Scan() {
  const [image, setImage] = useState(null)
  const [preview, setPreview] = useState(null)
  const [lat, setLat] = useState(null)
  const [lon, setLon] = useState(null)
  const [geoStatus, setGeoStatus] = useState('idle') // idle | loading | found | denied
  const { farmer } = useAuthStore()
  const [language, setLanguage] = useState(useUIStore.getState().language)
  const [cropType, setCropType] = useState('')
  const [phone, setPhone] = useState(farmer?.phone || '+919518948695')
  const navigate = useNavigate()
  const { isScanning, scanProgress, scanStage, startScan, updateProgress, setScanResult } = useScanStore()

  // Mentor Feature: Initial Plot Area & Crop Recommendation State
  const [plotAreaAcres, setPlotAreaAcres] = useState(2.5)
  const [district, setDistrict] = useState(farmer?.district || 'Guntur')
  const [stateName, setStateName] = useState(farmer?.state || 'Andhra Pradesh')
  const [recommendations, setRecommendations] = useState(null)
  const [recLoading, setRecLoading] = useState(false)
  const [activeTab, setActiveTab] = useState('plot_advisor') // 'plot_advisor' | 'disease_scanner'

  const handleFetchRecommendations = async (acres = plotAreaAcres) => {
    setRecLoading(true)
    try {
      const res = await api.scan.recommendCrops({
        plot_area_acres: parseFloat(acres) || 2.5,
        lat: lat || 16.306,
        lon: lon || 80.436,
        district: district || 'Guntur',
        state: stateName || 'Andhra Pradesh'
      })
      setRecommendations(res.data)
      toast.success(`Crop suitability computed for ${acres} Acre plot!`)
    } catch (err) {
      toast.error('Failed to compute crop recommendations.')
    } finally {
      setRecLoading(false)
    }
  }

  const onDrop = useCallback((files) => {
    const file = files[0]
    if (!file) return
    if (!file.type.startsWith('image/')) {
      toast.error('Please upload an image file.')
      return
    }
    setImage(file)
    setPreview(URL.createObjectURL(file))
  }, [])

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop, accept: { 'image/*': [] }, multiple: false,
    disabled: isScanning,
  })

  const getLocation = () => {
    if (!navigator.geolocation) {
      toast.error('Geolocation is not supported by your browser.')
      return
    }
    setGeoStatus('loading')
    navigator.geolocation.getCurrentPosition(
      async (pos) => {
        const latitude = pos.coords.latitude
        const longitude = pos.coords.longitude
        setLat(latitude)
        setLon(longitude)
        setGeoStatus('found')
        toast.success(`Location captured: ${latitude.toFixed(3)}°N, ${longitude.toFixed(3)}°E`)

        // Reverse Geocoding — auto detect District & State from GPS
        try {
          const resp = await fetch(`https://nominatim.openstreetmap.org/reverse?lat=${latitude}&lon=${longitude}&format=json`)
          const data = await resp.json()
          const addr = data.address || {}
          const derivedDistrict = addr.state_district || addr.district || addr.county || addr.city || 'Guntur'
          const derivedState = addr.state || 'Andhra Pradesh'
          setDistrict(derivedDistrict)
          setStateName(derivedState)
          toast.success(`District auto-detected: ${derivedDistrict}, ${derivedState}`)
        } catch (e) {
          console.log('Reverse geocoding fallback')
        }
      },
      () => {
        setGeoStatus('denied')
        toast.error('Location access denied. Forecast will use regional averages.')
      },
      { timeout: 8000 }
    )
  }

  const handleScan = async () => {
    if (!image) {
      toast.error('Please upload a leaf image first.')
      return
    }

    startScan()
    const formData = new FormData()
    formData.append('file', image)
    if (lat) formData.append('lat', lat)
    if (lon) formData.append('lon', lon)
    formData.append('language', language)
    if (cropType) formData.append('crop_type', cropType)
    if (phone) formData.append('phone', phone)

    // Simulate stage progress while API is processing
    let stage = 0
    const progressInterval = setInterval(() => {
      if (stage < STAGES.length - 1) {
        stage++
        updateProgress(STAGES[stage].label, Math.min(stage * 11, 95))
      }
    }, 1800)

    try {
      const res = await api.scan.analyze(formData)
      clearInterval(progressInterval)
      updateProgress('Complete', 100)

      // Strip large base64 blobs before storing in React state/router state
      // Only strip mask_base64 (4.5MB) — keep audio_base64 (~50KB) so voice works immediately
      const stripped = { ...res.data }
      if (stripped.segmentation) {
        stripped.segmentation = { ...stripped.segmentation }
        delete stripped.segmentation.mask_base64
      }

      setScanResult(stripped)

      // Automatically pop open WhatsApp Web with full 5-line report pre-filled!
      const clf = stripped.classification || {}
      const seg = stripped.segmentation || {}
      const forecast = stripped.forecast || {}
      const yieldEst = stripped.yield_estimate || {}
      const urg = stripped.urgency || {}
      const isHealthyFlag = (clf.disease_class?.toLowerCase().includes('healthy') || clf.disease_name?.toLowerCase().includes('healthy')) && (seg.severity_pct || 0) < 2.5

      const fullReportText = isHealthyFlag ? 
        `🌿 *Agronex Analysis — HEALTHY CROP*\n🟢 *ROUTINE — Monitor normally*\n\n🌱 Crop: ${clf.crop || 'Crop'}\n✨ *Great news!* No disease symptoms detected on your crop leaf.\n📊 Affected Area: 0.0%\n💰 Est. Financial Loss: ₹0\n\n💡 *Advisory:* Maintain regular irrigation, balanced N-P-K soil nutrients, and periodic field inspection.\n\n🔗 Full Dashboard Report: ${window.location.origin}/results/${stripped.scan_id || 'live'}`
        :
        `🌿 *Agronex Crop Health Analysis*\n${urg.banner_text || '🟠 ACT TODAY — Treat within 48 hours'}\n\n🦠 Disease: ${clf.disease_name || 'Crop Disease'}\n📊 Severity: ${(seg.severity_pct || 14.5).toFixed(1)}% leaf area affected\n📈 14-day spread risk: Without action, ${Math.round((forecast.spread_7d || 0.68) * 100)}% of your field is at risk within 10 days\n💰 Est. loss: Waiting 7 more days will cost you ₹${Math.round((yieldEst.yield_loss_now_pct || 18.5) * 450).toLocaleString()} in unrecoverable crop loss\n\n💊 Treatment: Apply Mancozeb 75% WP @ 2.5g/L within 48hrs\n📄 Source: ICAR IPM Extension Guidelines §4.2${(!isHealthyFlag && (yieldEst.yield_loss_now_pct >= 25.0)) ? '\n\n🛡️ *PMFBY Insurance Alert:* Your estimated yield loss exceeds the 25% threshold. Reply CLAIM to download your official claim document.' : ''}\n\n⚠️ _Please physically verify this finding and consult a local KVK officer before purchasing treatment._\n\n🔊 Voice advisory attached\n🔗 Full Dashboard Report: ${window.location.origin}/results/${stripped.scan_id || 'live'}`

      const encodedMsg = encodeURIComponent(fullReportText)
      const cleanTargetPhone = (phone || '+919518948695').replace('+', '').trim()
      const waUrl = `https://wa.me/${cleanTargetPhone}?text=${encodedMsg}`
      
      try {
        window.open(waUrl, '_blank')
      } catch (e) {
        console.warn('Pop-up blocked:', e)
      }

      toast.success(
        (t) => (
          <div style={{ display: 'flex', flexDirection: 'column', gap: 4 }}>
            <span>📱 WhatsApp Alert Generated for <b>{phone || '+919518948695'}</b>!</span>
            <a href={waUrl} target="_blank" rel="noopener noreferrer" style={{ color: '#4ade80', fontWeight: 700, textDecoration: 'underline', fontSize: '0.8rem' }}>
              Click here to open report in WhatsApp ➔
            </a>
          </div>
        ),
        { duration: 6000 }
      )
      setTimeout(() => navigate(`/results/${stripped.scan_id || ''}`, { state: { result: stripped } }), 800)
    } catch (err) {
      clearInterval(progressInterval)
      useScanStore.getState().clearScan()
      const msg = err.response?.data?.detail || 'Analysis failed. Please try again.'
      toast.error(msg)
    }
  }

  return (
    <div className="page animate-fade-in" style={{ maxWidth: 850, margin: '0 auto' }}>
      <div style={{ marginBottom: '1.5rem' }}>
        <h1 style={{ fontSize: '1.75rem', marginBottom: '0.4rem' }}>Crop Intelligence & Disease Scanner</h1>
        <p className="text-secondary text-sm">Calculate plot-specific crop suitability & perform 10-stage AI disease analysis</p>
      </div>

      {/* Navigation Tabs */}
      <div style={{ display: 'flex', gap: '8px', marginBottom: '1.5rem', background: 'var(--color-surface-2)', padding: '6px', borderRadius: '12px', border: '1px solid var(--color-border)' }}>
        <button
          onClick={() => setActiveTab('plot_advisor')}
          style={{
            flex: 1, padding: '10px 16px', borderRadius: '8px', fontWeight: 700, fontSize: '0.9rem',
            background: activeTab === 'plot_advisor' ? 'linear-gradient(135deg, #4ade80, #10b981)' : 'transparent',
            color: activeTab === 'plot_advisor' ? '#052e16' : 'var(--color-text-muted)',
            border: 'none', cursor: 'pointer', transition: 'all 0.2s ease', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '8px'
          }}
        >
          <span>🌾 Step 1: Plot Area & Crop Suitability Advisor</span>
        </button>

        <button
          onClick={() => setActiveTab('disease_scanner')}
          style={{
            flex: 1, padding: '10px 16px', borderRadius: '8px', fontWeight: 700, fontSize: '0.9rem',
            background: activeTab === 'disease_scanner' ? 'linear-gradient(135deg, #4ade80, #10b981)' : 'transparent',
            color: activeTab === 'disease_scanner' ? '#052e16' : 'var(--color-text-muted)',
            border: 'none', cursor: 'pointer', transition: 'all 0.2s ease', display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '8px'
          }}
        >
          <span>📸 Step 2: Leaf Disease Scanner & Forecast</span>
        </button>
      </div>

      {/* TAB 1: PLOT AREA & CROP SUITABILITY ADVISOR */}
      {activeTab === 'plot_advisor' && (
        <div className="animate-fade-in">
          {/* Plot Setup Card */}
          <div className="card mb-4" style={{ border: '1px solid var(--color-border-strong)' }}>
            <div className="section-title" style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: '1.1rem' }}>
              <span>📏 Plot Area & Soil Telemetry Setup</span>
            </div>

            <div className="grid-2 gap-4 mt-3">
              <div className="form-group">
                <label className="label" style={{ fontWeight: 700 }}>Total Plot Area (Acres)</label>
                <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
                  <input
                    type="number" className="input" min="0.25" max="50" step="0.25"
                    value={plotAreaAcres}
                    onChange={(e) => setPlotAreaAcres(e.target.value)}
                    style={{ fontSize: '1.1rem', fontWeight: 700, width: 110 }}
                  />
                  <input
                    type="range" min="0.5" max="10" step="0.5"
                    value={plotAreaAcres}
                    onChange={(e) => setPlotAreaAcres(e.target.value)}
                    style={{ flex: 1, accentColor: '#4ade80' }}
                  />
                </div>
                <span className="text-xs text-muted mt-1" style={{ display: 'block' }}>Set total plot acreage for yield & revenue projections</span>
              </div>

              <div className="form-group">
                <label className="label" style={{ fontWeight: 700 }}>District & State</label>
                <div style={{ display: 'flex', gap: 8 }}>
                  <input
                    type="text" className="input" placeholder="District"
                    value={district} onChange={(e) => setDistrict(e.target.value)}
                  />
                  <input
                    type="text" className="input" placeholder="State"
                    value={stateName} onChange={(e) => setStateName(e.target.value)}
                  />
                </div>
              </div>
            </div>

            <div style={{ marginTop: '1rem', display: 'flex', gap: 10, flexWrap: 'wrap', alignItems: 'center' }}>
              <button
                onClick={getLocation}
                className="btn btn-secondary btn-sm"
                disabled={geoStatus === 'loading'}
              >
                <MapPin size={14} />
                {geoStatus === 'found' ? `${lat?.toFixed(2)}°N, ${lon?.toFixed(2)}°E` : 'Capture Plot GPS'}
              </button>

              <button
                onClick={() => handleFetchRecommendations(plotAreaAcres)}
                className="btn btn-primary"
                disabled={recLoading}
                style={{ flex: 1, justifyContent: 'center' }}
              >
                {recLoading ? (
                  <>
                    <div className="animate-spin" style={{ width: 16, height: 16, border: '2px solid #0d1a0f', borderTopColor: 'transparent', borderRadius: '50%' }} />
                    Fetching Soil & Weather Telemetry...
                  </>
                ) : (
                  <>
                    <Leaf size={16} />
                    Calculate Crop Suitability ({plotAreaAcres} Acres)
                  </>
                )}
              </button>
            </div>
          </div>

          {/* Telemetry Diagnostics Bar */}
          {recommendations && (
            <div className="card mb-4" style={{ background: 'rgba(74,222,128,0.05)', border: '1px solid rgba(74,222,128,0.2)' }}>
              <div className="section-title" style={{ color: '#4ade80' }}>
                🌍 Live Satellite Weather & Soil Diagnostics ({recommendations.location.district})
              </div>
              <div className="grid-3 gap-3 mt-2 text-xs">
                <div style={{ background: 'var(--color-surface-2)', padding: '10px', borderRadius: '8px', border: '1px solid var(--color-border)' }}>
                  <div className="text-muted mb-1">Temperature (NASA)</div>
                  <div style={{ fontSize: '1rem', fontWeight: 800, color: '#f0fdf4' }}>{recommendations.plot_telemetry.avg_temperature_c}°C</div>
                </div>
                <div style={{ background: 'var(--color-surface-2)', padding: '10px', borderRadius: '8px', border: '1px solid var(--color-border)' }}>
                  <div className="text-muted mb-1">Relative Humidity</div>
                  <div style={{ fontSize: '1rem', fontWeight: 800, color: '#f0fdf4' }}>{recommendations.plot_telemetry.relative_humidity_pct}%</div>
                </div>
                <div style={{ background: 'var(--color-surface-2)', padding: '10px', borderRadius: '8px', border: '1px solid var(--color-border)' }}>
                  <div className="text-muted mb-1">7-Day Rainfall</div>
                  <div style={{ fontSize: '1rem', fontWeight: 800, color: '#f0fdf4' }}>{recommendations.plot_telemetry.rainfall_7d_mm} mm</div>
                </div>
                <div style={{ background: 'var(--color-surface-2)', padding: '10px', borderRadius: '8px', border: '1px solid var(--color-border)' }}>
                  <div className="text-muted mb-1">Soil pH (ISRIC)</div>
                  <div style={{ fontSize: '1rem', fontWeight: 800, color: '#4ade80' }}>{recommendations.plot_telemetry.soil_ph} pH</div>
                </div>
                <div style={{ background: 'var(--color-surface-2)', padding: '10px', borderRadius: '8px', border: '1px solid var(--color-border)' }}>
                  <div className="text-muted mb-1">Soil Moisture</div>
                  <div style={{ fontSize: '1rem', fontWeight: 800, color: '#4ade80' }}>{recommendations.plot_telemetry.soil_moisture_pct}%</div>
                </div>
                <div style={{ background: 'var(--color-surface-2)', padding: '10px', borderRadius: '8px', border: '1px solid var(--color-border)' }}>
                  <div className="text-muted mb-1">Organic Carbon</div>
                  <div style={{ fontSize: '1rem', fontWeight: 800, color: '#4ade80' }}>{recommendations.plot_telemetry.organic_carbon_g_kg} g/kg</div>
                </div>
              </div>
            </div>
          )}

          {/* Recommended Crop Cards Grid */}
          {recommendations?.recommended_crops ? (
            <div>
              <div className="section-title mb-3" style={{ fontSize: '1.1rem', color: '#f0fdf4' }}>
                🌾 Recommended Crops for {recommendations.plot_area_acres} Acres (Ranked by Agronomic Suitability)
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(360px, 1fr))', gap: '1rem' }}>
                {recommendations.recommended_crops.map((crop, idx) => (
                  <div key={crop.crop_name} className="card" style={{ border: idx === 0 ? '1px solid #4ade80' : '1px solid var(--color-border)', position: 'relative' }}>
                    {idx === 0 && (
                      <span style={{ position: 'absolute', top: 12, right: 12, background: 'linear-gradient(135deg, #4ade80, #10b981)', color: '#052e16', padding: '4px 10px', borderRadius: 9999, fontSize: '0.7rem', fontWeight: 800 }}>
                        ★ TOP MATCH
                      </span>
                    )}

                    <div style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: '0.75rem' }}>
                      <span style={{ fontSize: '2rem' }}>{crop.icon}</span>
                      <div>
                        <div style={{ fontWeight: 800, fontSize: '1.1rem', color: '#ffffff' }}>{crop.crop_name}</div>
                        <div style={{ fontSize: '0.75rem', color: '#86efac', fontWeight: 600 }}>{crop.category} · {crop.sowing_season}</div>
                      </div>
                    </div>

                    <div style={{ display: 'flex', gap: 8, marginBottom: '0.75rem' }}>
                      <div style={{ background: 'rgba(74,222,128,0.1)', border: '1px solid rgba(74,222,128,0.2)', padding: '6px 12px', borderRadius: 8, flex: 1, textAlign: 'center' }}>
                        <div className="text-xs text-muted">Suitability</div>
                        <div style={{ fontWeight: 800, color: '#4ade80', fontSize: '1rem' }}>{crop.suitability_score}%</div>
                      </div>

                      <div style={{ background: 'rgba(251,191,36,0.1)', border: '1px solid rgba(251,191,36,0.2)', padding: '6px 12px', borderRadius: 8, flex: 1, textAlign: 'center' }}>
                        <div className="text-xs text-muted">Est. Total Yield</div>
                        <div style={{ fontWeight: 800, color: '#fbbf24', fontSize: '1rem' }}>{crop.projected_yield_tons} Tons</div>
                      </div>

                      <div style={{ background: 'rgba(56,189,248,0.1)', border: '1px solid rgba(56,189,248,0.2)', padding: '6px 12px', borderRadius: 8, flex: 1, textAlign: 'center' }}>
                        <div className="text-xs text-muted">Est. Revenue</div>
                        <div style={{ fontWeight: 800, color: '#38bdf8', fontSize: '1rem' }}>₹{crop.est_gross_revenue_inr.toLocaleString()}</div>
                      </div>
                    </div>

                    <p className="text-xs text-muted mb-3" style={{ lineHeight: 1.5 }}>
                      💡 <b>Agronomic Tip:</b> {crop.agronomic_tip}
                    </p>

                    <button
                      className="btn btn-secondary btn-sm w-full"
                      onClick={() => {
                        setCropType(crop.crop_name.toLowerCase().split(' ')[0])
                        setActiveTab('disease_scanner')
                        toast.success(`Selected ${crop.crop_name} for Leaf Disease Scanning!`)
                      }}
                      style={{ justifyContent: 'center', color: '#4ade80', borderColor: 'rgba(74,222,128,0.3)' }}
                    >
                      <Camera size={14} /> Scan Leaves for {crop.crop_name}
                    </button>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <div className="card text-center p-5">
              <Leaf size={32} color="#4ade80" style={{ margin: '0 auto 12px' }} />
              <div className="font-semibold text-lg mb-2">Plot Crop Suitability Calculator</div>
              <p className="text-muted text-sm max-w-md margin-auto mb-4">
                Enter your plot size above and click <b>Calculate Crop Suitability</b> to fetch live soil & NASA weather data and see what crops will produce maximum yield.
              </p>
              <button
                className="btn btn-primary"
                onClick={() => handleFetchRecommendations(plotAreaAcres)}
                disabled={recLoading}
                style={{ margin: '0 auto' }}
              >
                Calculate Crop Suitability ({plotAreaAcres} Acres)
              </button>
            </div>
          )}
        </div>
      )}

      {/* TAB 2: DISEASE SCANNER & 10-STAGE AI PIPELINE */}
      {activeTab === 'disease_scanner' && (
        <div className="animate-fade-in">
          {/* Image Upload */}
          <div className="card mb-4">
            <div className="section-title">Leaf Image</div>
            {preview ? (
              <div style={{ position: 'relative' }}>
                <img
                  src={preview} alt="Leaf preview"
                  style={{ width: '100%', maxHeight: 300, objectFit: 'cover', borderRadius: 'var(--radius)', border: '1px solid var(--color-border)' }}
                />
                {!isScanning && (
                  <button
                    onClick={() => { setImage(null); setPreview(null) }}
                    style={{
                      position: 'absolute', top: 8, right: 8,
                      background: 'rgba(13,26,15,0.8)', border: '1px solid var(--color-border)',
                      borderRadius: '50%', width: 32, height: 32,
                      display: 'flex', alignItems: 'center', justifyContent: 'center',
                      cursor: 'pointer', color: 'var(--color-text)',
                    }}
                  >
                    <X size={14} />
                  </button>
                )}
                <div className="flex items-center gap-2 mt-3">
                  <div style={{ width: 8, height: 8, borderRadius: '50%', background: 'var(--color-primary)' }} />
                  <span className="text-xs text-secondary">Image loaded — ready for analysis</span>
                </div>
              </div>
            ) : (
              <div
                {...getRootProps()}
                style={{
                  border: `2px dashed ${isDragActive ? 'var(--color-primary)' : 'var(--color-border)'}`,
                  borderRadius: 'var(--radius-lg)',
                  padding: '3rem 1.5rem',
                  textAlign: 'center',
                  cursor: 'pointer',
                  transition: 'var(--transition)',
                  background: isDragActive ? 'var(--color-primary-glow)' : 'var(--color-surface-2)',
                }}
              >
                <input {...getInputProps()} />
                <div className="animate-float" style={{ width: 64, height: 64, margin: '0 auto 1rem', borderRadius: 'var(--radius-xl)', background: 'var(--color-primary-glow)', border: '1px solid var(--color-border-strong)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                  <Upload size={28} color="var(--color-primary)" />
                </div>
                <div className="font-semibold mb-2">{isDragActive ? 'Drop the image here' : 'Upload leaf photo'}</div>
                <div className="text-sm text-muted mb-4">Drag & drop or click to browse · JPEG, PNG, WebP</div>
                <div className="flex items-center gap-2 justify-center text-xs text-muted">
                  <Leaf size={12} />
                  <span>Works best with close-up, well-lit leaf photos</span>
                </div>
              </div>
            )}
          </div>

          {/* Options Row */}
          <div className="grid-2 mb-4">
            {/* Location */}
            <div className="card">
              <div className="section-title">Plot Location & Acreage</div>
              <div className="text-xs text-muted mb-3" style={{ lineHeight: 1.6 }}>
                Plot Area: <b>{plotAreaAcres} Acres</b>. Location enables satellite weather + soil data.
              </div>
              <button
                onClick={getLocation}
                className="btn btn-secondary btn-sm w-full"
                disabled={geoStatus === 'loading' || geoStatus === 'found'}
                style={{
                  color: geoStatus === 'found' ? 'var(--color-primary)' : undefined,
                  borderColor: geoStatus === 'found' ? 'var(--color-primary-dim)' : undefined,
                }}
              >
                {geoStatus === 'loading' ? (
                  <div className="animate-spin" style={{ width: 14, height: 14, border: '2px solid currentColor', borderTopColor: 'transparent', borderRadius: '50%' }} />
                ) : (
                  <MapPin size={14} />
                )}
                {geoStatus === 'found' ? `${lat?.toFixed(2)}°N, ${lon?.toFixed(2)}°E` :
                 geoStatus === 'loading' ? 'Locating...' :
                 geoStatus === 'denied' ? 'Denied (using averages)' : 'Capture GPS location'}
              </button>
            </div>

            {/* Options */}
            <div className="card">
              <div className="section-title">Options</div>
              <div className="form-group mb-3">
                <label className="label">Crop type (optional)</label>
                <select
                  className="input"
                  value={cropType}
                  onChange={(e) => setCropType(e.target.value)}
                  style={{ cursor: 'pointer' }}
                >
                  <option value="">Auto-detect</option>
                  <option value="strawberry">Strawberry</option>
                  <option value="tomato">Tomato</option>
                  <option value="potato">Potato</option>
                  <option value="corn">Corn / Maize</option>
                  <option value="apple">Apple</option>
                  <option value="grape">Grape</option>
                  <option value="pepper">Pepper</option>
                  <option value="cherry">Cherry</option>
                  <option value="peach">Peach</option>
                  <option value="blueberry">Blueberry</option>
                  <option value="orange">Orange / Citrus</option>
                  <option value="squash">Squash</option>
                  <option value="soybean">Soybean</option>
                  <option value="raspberry">Raspberry</option>
                  <option value="wheat">Wheat</option>
                  <option value="rice">Rice</option>
                  <option value="other">Other</option>
                </select>
              </div>
              <div className="form-group">
                <label className="label">Result language</label>
                <LanguageSelector value={language} onChange={setLanguage} />
              </div>
              <div className="form-group" style={{ gridColumn: 'span 2' }}>
                <label className="label" style={{ color: 'var(--color-primary)', fontWeight: 700, display: 'flex', alignItems: 'center', gap: 6 }}>
                  <span>📱 Instant WhatsApp Alert Number</span>
                </label>
                <input
                  className="input"
                  type="text"
                  value={phone}
                  onChange={(e) => setPhone(e.target.value)}
                  placeholder="+919518948695"
                  style={{ borderColor: 'var(--color-border-strong)', background: 'var(--color-surface-2)', color: 'var(--color-text)' }}
                />
                <div style={{ marginTop: '0.6rem', padding: '0.75rem', borderRadius: 10, background: 'var(--color-surface-2)', border: '1px solid var(--color-border)', display: 'flex', alignItems: 'center', justifyContent: 'space-between', flexWrap: 'wrap', gap: 8 }}>
                  <div style={{ fontSize: '0.78rem', color: 'var(--color-text)', lineHeight: 1.4, fontWeight: 500 }}>
                    To receive automated SMS & voice reports on WhatsApp: Click below once to send <code>join somewhere-nearer</code> to Twilio!
                  </div>
                  <a
                    href="https://wa.me/14155238886?text=join%20somewhere-nearer"
                    target="_blank"
                    rel="noopener noreferrer"
                    style={{
                      background: '#00a884', color: '#ffffff', fontWeight: 700, fontSize: '0.75rem', padding: '6px 14px', borderRadius: 999, textDecoration: 'none', display: 'inline-flex', alignItems: 'center', gap: 4, flexShrink: 0
                    }}
                  >
                    💬 Join WhatsApp Sandbox
                  </a>
                </div>
              </div>
            </div>
          </div>

          {/* Pipeline Progress */}
          {isScanning && (
            <div className="card mb-4 animate-scale-in card-glow">
              <div className="flex items-center gap-3 mb-4">
                <div className="animate-spin" style={{ width: 20, height: 20, border: '2px solid var(--color-primary)', borderTopColor: 'transparent', borderRadius: '50%' }} />
                <div>
                  <div className="font-semibold text-sm">{scanStage}</div>
                  <div className="text-xs text-muted">Running 10-stage AI pipeline...</div>
                </div>
                <div className="font-display font-bold text-primary" style={{ marginLeft: 'auto', fontSize: '1.25rem' }}>
                  {scanProgress}%
                </div>
              </div>
              <div className="progress-track">
                <div className="progress-fill" style={{ width: `${scanProgress}%` }} />
              </div>
              <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.5rem', marginTop: '1rem' }}>
                {STAGES.slice(0, 9).map((s, i) => (
                  <div
                    key={s.label}
                    style={{
                      fontSize: '0.7rem', padding: '0.25rem 0.5rem',
                      borderRadius: 4, border: '1px solid var(--color-border)',
                      background: scanProgress >= (i + 1) * 11 ? 'var(--color-primary-glow)' : 'var(--color-surface-2)',
                      color: scanProgress >= (i + 1) * 11 ? 'var(--color-primary)' : 'var(--color-text-muted)',
                      transition: 'var(--transition)',
                    }}
                  >
                    {s.emoji} {s.label}
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Advisory Warning */}
          {!isScanning && (
            <div className="verification-banner mb-4">
              <div className="flex items-center gap-2 mb-1">
                <AlertCircle size={14} color="var(--color-primary)" />
                <span className="font-semibold text-sm" style={{ color: 'var(--color-primary)' }}>Decision Support — Not a Prescription</span>
              </div>
              Results are model-generated estimates. Always physically inspect affected leaves and consult a local agricultural officer before applying any treatment.
            </div>
          )}

          {/* Submit Button */}
          <button
            onClick={handleScan}
            className="btn btn-primary btn-lg w-full"
            disabled={isScanning || !image}
            style={{ fontSize: '1rem' }}
          >
            {isScanning ? (
              <>
                <div className="animate-spin" style={{ width: 18, height: 18, border: '2px solid #0d1a0f', borderTopColor: 'transparent', borderRadius: '50%' }} />
                Analyzing Leaf...
              </>
            ) : (
              <>
                <Leaf size={18} />
                Run Full 10-Stage AI Analysis
                <ChevronRight size={18} />
              </>
            )}
          </button>

          {!image && !isScanning && (
            <p className="text-xs text-muted text-center mt-3">Upload a leaf image above to enable analysis</p>
          )}
        </div>
      )}
    </div>
  )
}
