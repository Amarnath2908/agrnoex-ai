import axios from 'axios'
import { useAuthStore } from '../store'

const API = axios.create({ baseURL: '/api/v1' })

API.interceptors.request.use((config) => {
  const token = useAuthStore.getState().token || localStorage.getItem('agriguard_token')
  if (token) config.headers.Authorization = `Bearer ${token}`
  return config
})

API.interceptors.response.use(
  (res) => res,
  (err) => {
    const isAuthEndpoint = err.config?.url?.includes('/auth/login') || err.config?.url?.includes('/auth/register')
    if (err.response?.status === 401 && !isAuthEndpoint) {
      useAuthStore.getState().logout()
      window.location.href = '/login'
    }
    return Promise.reject(err)
  }
)

export default {
  auth: {
    register: (data) => API.post('/auth/register', data),
    login: (data) => API.post('/auth/login', data),
    profile: () => API.get('/auth/profile'),
  },
  scan: {
    analyze: (formData) =>
      API.post('/scan/analyze', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      }),
    get: (scanId) => API.get(`/scan/${scanId}`),
    recommendCrops: (data) => API.post('/scan/recommend-crops', data),
    voiceQuery: (formData) => API.post('/scan/voice-query', formData),
    chat: (data) => API.post('/scan/chat', data),
  },
  history: {
    list: () => API.get('/history/'),
    timeline: () => API.get('/history/timeline'),
    verify: (scanId, data) => API.post(`/history/${scanId}/verify`, null, { params: data }),
  },
  alerts: {
    list: () => API.get('/alerts/'),
    markRead: (alertId) => API.post(`/alerts/${alertId}/read`),
  },
  insights: {
    heatmap: () => API.get('/insights/heatmap'),
    topDiseases: () => API.get('/insights/top-diseases'),
  },
  insurance: {
    downloadClaimPDF: (scanId) => API.get(`/insurance/claim/${scanId}/pdf`, { responseType: 'blob' }),
  },
}
