import { create } from 'zustand'
import { persist } from 'zustand/middleware'

export const useAuthStore = create(
  persist(
    (set, get) => ({
      token: null,
      farmer: null,
      isAuthenticated: false,
      login: (token, farmer) => {
        localStorage.setItem('agriguard_token', token)
        set({ token, farmer, isAuthenticated: true })
      },
      logout: () => {
        localStorage.removeItem('agriguard_token')
        localStorage.removeItem('agriguard_farmer')
        useScanStore.getState().clearScan()
        set({ token: null, farmer: null, isAuthenticated: false })
      },
      updateFarmer: (data) => set({ farmer: { ...get().farmer, ...data } }),
    }),
    { name: 'agriguard_auth', partialize: (s) => ({ token: s.token, farmer: s.farmer, isAuthenticated: s.isAuthenticated }) }
  )
)

export const useScanStore = create((set, get) => ({
  currentScan: null,
  scanResult: null,
  scanProgress: 0,
  scanStage: '',
  isScanning: false,
  setCurrentScan: (scan) => set({ currentScan: scan }),
  setScanResult: (result) => set({ scanResult: result, isScanning: false }),
  startScan: () => set({ isScanning: true, scanProgress: 0, scanStage: 'Initializing...', scanResult: null }),
  updateProgress: (stage, progress) => set({ scanStage: stage, scanProgress: progress }),
  clearScan: () => set({ currentScan: null, scanResult: null, scanProgress: 0, scanStage: '', isScanning: false }),
}))

export const useUIStore = create((set) => ({
  language: localStorage.getItem('agriguard_lang') || 'en',
  sidebarOpen: false,
  sidebarCollapsed: false,
  alertCount: 0,
  setLanguage: (lang) => {
    localStorage.setItem('agriguard_lang', lang)
    set({ language: lang })
  },
  toggleSidebar: () => set((s) => ({ sidebarOpen: !s.sidebarOpen, sidebarCollapsed: !s.sidebarCollapsed })),
  setSidebarOpen: (open) => set({ sidebarOpen: open }),
  setAlertCount: (count) => set({ alertCount: count }),
}))
