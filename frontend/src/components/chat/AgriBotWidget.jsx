import { useState, useRef, useEffect } from 'react'
import { Mic, MicOff, Volume2, VolumeX, X, Sprout, Sparkles, AlertTriangle, Shield, Leaf, RefreshCw } from 'lucide-react'
import { useAuthStore, useScanStore } from '../../store'
import api from '../../services/api'

export default function AgriBotWidget({ currentScanId }) {
  const { farmer } = useAuthStore()
  const { scanResult } = useScanStore()
  const [isOpen, setIsOpen] = useState(false)
  const [isListening, setIsListening] = useState(false)
  const [isSpeaking, setIsSpeaking] = useState(false)
  const [loading, setLoading] = useState(false)
  const [lastUserSpeech, setLastUserSpeech] = useState('')
  const [lastBotReply, setLastBotReply] = useState(`Namaste ${farmer?.name ? farmer.name.split(' ')[0] : 'Kisan Ji'}! I am Kisan Mitra, your Sovereign Voice AI Assistant. Tap the microphone and speak your question in Telugu, Hindi, Tamil, or English!`)
  const chatEndRef = useRef(null)

  // Auto-open when critical alert arrives
  useEffect(() => {
    const urg = scanResult?.urgency
    if (urg && ['CRITICAL', 'ACT TODAY'].includes(urg.level)) {
      setIsOpen(true)
      const alertMsg = `⚠️ Critical Field Alert (${urg.score}/100). Tap the microphone to ask me about your diagnosis, ICAR treatment dosage, or PMFBY claim.`
      setLastBotReply(alertMsg)
    }
  }, [scanResult])

  const speakText = (text) => {
    if (!('speechSynthesis' in window)) return
    window.speechSynthesis.cancel()
    const cleanStr = text.replace(/[*#_]/g, '')
    const utterance = new SpeechSynthesisUtterance(cleanStr)
    const selectedLang = localStorage.getItem('agriguard_lang') || 'en'
    
    if (selectedLang === 'hi') utterance.lang = 'hi-IN'
    else if (selectedLang === 'te') utterance.lang = 'te-IN'
    else if (selectedLang === 'ta') utterance.lang = 'ta-IN'
    else utterance.lang = 'en-IN'
    
    utterance.rate = 0.95
    utterance.onstart = () => setIsSpeaking(true)
    utterance.onend = () => setIsSpeaking(false)
    utterance.onerror = () => setIsSpeaking(false)
    window.speechSynthesis.speak(utterance)
  }

  const stopSpeaking = () => {
    if ('speechSynthesis' in window) {
      window.speechSynthesis.cancel()
    }
    setIsSpeaking(false)
  }

  const handleVoiceQuery = async (queryText) => {
    if (!queryText || loading) return
    stopSpeaking()
    setLastUserSpeech(queryText)
    setLoading(true)

    try {
      const res = await api.scan.chat({
        message: queryText,
        scan_id: currentScanId || scanResult?.scan_id || null,
        language: localStorage.getItem('agriguard_lang') || 'en',
      })
      const reply = res.data.reply || 'Inspect your crop foliage daily and consult your local KVK scientist for region-specific advice.'
      setLastBotReply(reply)
      speakText(reply)
    } catch (err) {
      const fallback = 'Kisan Mitra is in offline mode. Maintain regular plot irrigation and consult your local Krishi Vigyan Kendra (KVK).'
      setLastBotReply(fallback)
      speakText(fallback)
    } finally {
      setLoading(false)
    }
  }

  const startListening = () => {
    stopSpeaking()
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition
    if (!SpeechRecognition) {
      alert('Voice Recognition is not supported in this browser. Please use Chrome or Edge.')
      return
    }

    const recognition = new SpeechRecognition()
    const selectedLang = localStorage.getItem('agriguard_lang') || 'en'
    if (selectedLang === 'hi') recognition.lang = 'hi-IN'
    else if (selectedLang === 'te') recognition.lang = 'te-IN'
    else if (selectedLang === 'ta') recognition.lang = 'ta-IN'
    else recognition.lang = 'en-US'

    recognition.interimResults = false
    recognition.onstart = () => setIsListening(true)
    recognition.onend = () => setIsListening(false)
    recognition.onresult = (e) => {
      const transcript = e.results[0][0].transcript
      handleVoiceQuery(transcript)
    }
    recognition.onerror = () => setIsListening(false)
    recognition.start()
  }

  const sampleVoicePrompts = [
    { label: '🩺 What is the best treatment for Tomato Late Blight?', query: 'What is the best ICAR treatment for Tomato Late Blight?' },
    { label: '🛡️ Am I eligible for PMFBY insurance claim payout?', query: 'Am I eligible for PMFBY crop insurance claim payout?' },
    { label: '🌾 What fertilizer should I apply for my plot in Guntur?', query: 'What fertilizer and soil nutrients should I apply for my 2.5 Acre plot in Guntur?' },
    { label: '📈 How much loss will I get if I delay spray by 7 days?', query: 'How much financial yield loss will I get if I delay spraying fungicide by 7 days?' },
  ]

  return (
    <div style={{ position: 'fixed', bottom: '24px', right: '24px', zIndex: 1000 }}>
      {/* Floating Trigger Button */}
      {!isOpen && (
        <button
          onClick={() => setIsOpen(true)}
          style={{
            background: 'linear-gradient(135deg, #10b981 0%, #059669 100%)',
            color: '#052e16',
            border: '2px solid rgba(74,222,128,0.5)',
            borderRadius: '9999px',
            padding: '12px 22px',
            display: 'flex',
            alignItems: 'center',
            gap: '12px',
            boxShadow: '0 10px 30px rgba(16, 185, 129, 0.4)',
            cursor: 'pointer',
            fontWeight: 800,
            fontSize: '0.9rem',
            transition: 'all 0.2s ease',
          }}
          onMouseEnter={(e) => (e.currentTarget.style.transform = 'scale(1.05)')}
          onMouseLeave={(e) => (e.currentTarget.style.transform = 'scale(1)')}
        >
          <div style={{ width: 28, height: 28, borderRadius: '50%', background: '#052e16', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
            <Mic size={16} color="#4ade80" />
          </div>
          <span style={{ color: '#ffffff', letterSpacing: '0.02em' }}>Voice Assistant — Kisan Mitra</span>
          <span className="animate-pulse" style={{ width: 10, height: 10, borderRadius: '50%', background: '#4ade80' }} />
        </button>
      )}

      {/* Siri-Style Voice Modal Overlay */}
      {isOpen && (
        <div
          style={{
            width: '400px',
            background: 'linear-gradient(180deg, #092e15 0%, #0b1a0e 100%)',
            border: '2px solid rgba(74,222,128,0.3)',
            borderRadius: '24px',
            boxShadow: '0 25px 60px rgba(0,0,0,0.7)',
            display: 'flex',
            flexDirection: 'column',
            overflow: 'hidden',
            animation: 'scaleIn 0.25s ease-out',
          }}
        >
          {/* Header */}
          <div
            style={{
              padding: '16px 20px',
              background: 'rgba(5,46,22,0.8)',
              borderBottom: '1px solid rgba(74,222,128,0.2)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'space-between',
            }}
          >
            <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
              <div
                style={{
                  width: '36px',
                  height: '36px',
                  borderRadius: '50%',
                  background: 'linear-gradient(135deg, rgba(74,222,128,0.3), rgba(16,185,129,0.1))',
                  border: '1px solid rgba(74,222,128,0.5)',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                }}
              >
                <Sparkles size={20} color="#4ade80" />
              </div>
              <div>
                <div style={{ fontWeight: 800, fontSize: '0.95rem', color: '#f0fdf4', fontFamily: 'Outfit, sans-serif' }}>Kisan Mitra Voice AI</div>
                <div style={{ fontSize: '0.72rem', color: '#4ade80', fontWeight: 600 }}>Sovereign Multilingual Voice Mode</div>
              </div>
            </div>
            <button
              onClick={() => {
                stopSpeaking()
                setIsOpen(false)
              }}
              style={{ background: 'rgba(255,255,255,0.08)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: '50%', width: 30, height: 30, display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#fff', cursor: 'pointer' }}
            >
              <X size={16} />
            </button>
          </div>

          {/* Voice Sphere Container */}
          <div style={{ padding: '2rem 1.5rem 1rem', textAlign: 'center', display: 'flex', flexDirection: 'column', alignItems: 'center' }}>
            {/* Animated Siri-Style Orb */}
            <div
              onClick={isListening ? () => {} : startListening}
              style={{
                width: 110,
                height: 110,
                borderRadius: '50%',
                background: isListening
                  ? 'radial-gradient(circle, #ef4444 0%, #991b1b 100%)'
                  : isSpeaking
                  ? 'radial-gradient(circle, #4ade80 0%, #059669 100%)'
                  : loading
                  ? 'radial-gradient(circle, #fb923c 0%, #c2410c 100%)'
                  : 'radial-gradient(circle, #10b981 0%, #044e29 100%)',
                boxShadow: isListening
                  ? '0 0 40px #ef4444, inset 0 0 20px #ffffff80'
                  : isSpeaking
                  ? '0 0 40px #4ade80, inset 0 0 20px #ffffff80'
                  : loading
                  ? '0 0 40px #fb923c, inset 0 0 20px #ffffff80'
                  : '0 0 30px rgba(74,222,128,0.4), inset 0 0 15px rgba(255,255,255,0.3)',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                cursor: 'pointer',
                transition: 'all 0.3s ease',
                position: 'relative',
              }}
            >
              {/* Wave Rings */}
              {(isListening || isSpeaking || loading) && (
                <div
                  className="animate-ping"
                  style={{
                    position: 'absolute',
                    inset: -10,
                    borderRadius: '50%',
                    border: `2px solid ${isListening ? '#ef4444' : isSpeaking ? '#4ade80' : '#fb923c'}`,
                    opacity: 0.6,
                  }}
                />
              )}
              {isListening ? (
                <MicOff size={42} color="#ffffff" />
              ) : isSpeaking ? (
                <Volume2 size={42} color="#052e16" className="animate-pulse" />
              ) : loading ? (
                <RefreshCw size={38} color="#ffffff" className="animate-spin" />
              ) : (
                <Mic size={42} color="#ffffff" />
              )}
            </div>

            {/* Status Indicator Pill */}
            <div
              style={{
                marginTop: '1.25rem',
                padding: '6px 16px',
                borderRadius: 999,
                fontSize: '0.78rem',
                fontWeight: 700,
                background: isListening
                  ? 'rgba(239,68,68,0.2)'
                  : isSpeaking
                  ? 'rgba(74,222,128,0.2)'
                  : loading
                  ? 'rgba(251,146,60,0.2)'
                  : 'rgba(255,255,255,0.08)',
                color: isListening ? '#f87171' : isSpeaking ? '#4ade80' : loading ? '#fb923c' : 'rgba(240,253,244,0.8)',
                border: `1px solid ${isListening ? 'rgba(239,68,68,0.4)' : isSpeaking ? 'rgba(74,222,128,0.4)' : loading ? 'rgba(251,146,60,0.4)' : 'rgba(255,255,255,0.15)'}`,
                display: 'inline-flex',
                alignItems: 'center',
                gap: 6,
              }}
            >
              {isListening ? '🔴 Listening to your voice...' :
               isSpeaking ? '🔊 Kisan Mitra Speaking...' :
               loading ? '⚡ ICAR RAG Vector Knowledge Retrieval...' :
               '🎙️ Tap Orb to Speak with AI'}
            </div>
          </div>

          {/* Spoken Exchange Transcript Display */}
          <div style={{ padding: '0 1.25rem 1rem', maxHeight: 180, overflowY: 'auto' }}>
            {lastUserSpeech && (
              <div style={{ background: 'rgba(74,222,128,0.15)', border: '1px solid rgba(74,222,128,0.3)', borderRadius: 12, padding: '10px 14px', marginBottom: '8px', fontSize: '0.8rem', color: '#4ade80', fontWeight: 600 }}>
                <b>You Spoke:</b> "{lastUserSpeech}"
              </div>
            )}
            <div style={{ background: 'rgba(255,255,255,0.04)', border: '1px solid rgba(255,255,255,0.1)', borderRadius: 12, padding: '12px 14px', fontSize: '0.82rem', color: 'rgba(240,253,244,0.9)', lineHeight: 1.6 }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 6 }}>
                <span className="font-bold text-xs" style={{ color: '#4ade80' }}>🌾 Kisan Mitra Spoken Advisory</span>
                {isSpeaking ? (
                  <button onClick={stopSpeaking} style={{ background: 'rgba(239,68,68,0.2)', border: 'none', borderRadius: 6, padding: '2px 8px', color: '#f87171', fontSize: '0.7rem', fontWeight: 700, cursor: 'pointer' }}>
                    <VolumeX size={12} /> Stop Audio
                  </button>
                ) : (
                  <button onClick={() => speakText(lastBotReply)} style={{ background: 'rgba(74,222,128,0.2)', border: 'none', borderRadius: 6, padding: '2px 8px', color: '#4ade80', fontSize: '0.7rem', fontWeight: 700, cursor: 'pointer' }}>
                    <Volume2 size={12} /> Replay Spoken Audio
                  </button>
                )}
              </div>
              {lastBotReply}
            </div>
          </div>

          {/* Suggested Voice Questions Below (1-Click Voice Action Chips) */}
          <div style={{ padding: '1rem 1.25rem 1.25rem', background: 'rgba(0,0,0,0.3)', borderTop: '1px solid rgba(255,255,255,0.08)' }}>
            <div className="text-xs font-semibold mb-2" style={{ color: 'rgba(240,253,244,0.6)', textTransform: 'uppercase', letterSpacing: '0.05em' }}>
              Suggested Voice Questions (Click to Ask AI):
            </div>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
              {sampleVoicePrompts.map((p, idx) => (
                <button
                  key={idx}
                  onClick={() => handleVoiceQuery(p.query)}
                  style={{
                    textAlign: 'left',
                    background: 'rgba(255,255,255,0.05)',
                    border: '1px solid rgba(255,255,255,0.1)',
                    borderRadius: 10,
                    padding: '8px 12px',
                    color: '#f0fdf4',
                    fontSize: '0.76rem',
                    fontWeight: 500,
                    cursor: 'pointer',
                    transition: 'all 0.15s ease',
                  }}
                  onMouseEnter={(e) => {
                    e.currentTarget.style.background = 'rgba(74,222,128,0.15)'
                    e.currentTarget.style.borderColor = 'rgba(74,222,128,0.4)'
                  }}
                  onMouseLeave={(e) => {
                    e.currentTarget.style.background = 'rgba(255,255,255,0.05)'
                    e.currentTarget.style.borderColor = 'rgba(255,255,255,0.1)'
                  }}
                >
                  {p.label}
                </button>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
