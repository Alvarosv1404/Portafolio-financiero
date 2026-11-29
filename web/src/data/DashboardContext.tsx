import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
  useState,
} from 'react'
import type { ReactNode } from 'react'
import { mockDashboard } from './mockDashboard'
import type { BacktestResult, DashboardData } from './types'

type DataStatus = 'loading' | 'live' | 'offline'
type BacktestStatus = 'idle' | 'loading' | 'ready' | 'error'

interface DashboardContextValue {
  data: DashboardData
  status: DataStatus
  error: string | null
  refreshing: boolean
  lastFetched: Date | null
  refresh: () => void
  backtest: BacktestResult | null
  backtestStatus: BacktestStatus
  backtestError: string | null
  loadBacktest: (force?: boolean) => void
}

const DashboardContext = createContext<DashboardContextValue | null>(null)

const API_URL = import.meta.env.VITE_API_URL ?? '/api/dashboard'
const BACKTEST_API_URL = API_URL.replace(/\/api\/dashboard\/?$/, '/api/backtest')
const AUTO_REFRESH_MS = 5 * 60 * 1000

export function DashboardProvider({ children }: { children: ReactNode }) {
  const [data, setData] = useState<DashboardData>(mockDashboard)
  const [status, setStatus] = useState<DataStatus>('loading')
  const [error, setError] = useState<string | null>(null)
  const [refreshing, setRefreshing] = useState(false)
  const [lastFetched, setLastFetched] = useState<Date | null>(null)
  const [backtest, setBacktest] = useState<BacktestResult | null>(null)
  const [backtestStatus, setBacktestStatus] = useState<BacktestStatus>('idle')
  const [backtestError, setBacktestError] = useState<string | null>(null)
  const backtestLoading = useRef(false)
  const backtestLoaded = useRef(false)
  const mounted = useRef(true)

  const load = useCallback(async (force: boolean) => {
    setRefreshing(true)
    setError(null)
    const controller = new AbortController()
    const timeout = window.setTimeout(() => controller.abort(), 180_000)
    try {
      const url = force ? `${API_URL}?refresh=true` : API_URL
      const response = await fetch(url, { signal: controller.signal })
      if (!response.ok) {
        throw new Error(`La API respondió ${response.status}`)
      }
      const payload = (await response.json()) as DashboardData
      if (!mounted.current) return
      setData(payload)
      setStatus(payload.meta.isLive ? 'live' : 'offline')
      setLastFetched(new Date())
      if (!payload.meta.isLive && payload.meta.warnings.length) {
        setError(payload.meta.warnings[payload.meta.warnings.length - 1])
      }
    } catch (caught) {
      if (!mounted.current) return
      const message =
        caught instanceof DOMException && caught.name === 'AbortError'
          ? 'La descarga tardó más de 3 minutos.'
          : caught instanceof Error
            ? caught.message
            : 'No se pudo conectar con el motor.'
      setError(message)
      setStatus('offline')
    } finally {
      window.clearTimeout(timeout)
      if (mounted.current) setRefreshing(false)
    }
  }, [])

  useEffect(() => {
    mounted.current = true
    void load(false)
    const interval = window.setInterval(() => void load(false), AUTO_REFRESH_MS)
    return () => {
      mounted.current = false
      window.clearInterval(interval)
    }
  }, [load])

  const refresh = useCallback(() => {
    void load(true)
  }, [load])

  const loadBacktest = useCallback(async (force = false) => {
    if (backtestLoading.current || (backtestLoaded.current && !force)) return
    backtestLoading.current = true
    setBacktestStatus('loading')
    setBacktestError(null)
    const controller = new AbortController()
    const timeout = window.setTimeout(() => controller.abort(), 300_000)
    try {
      const response = await fetch(BACKTEST_API_URL, { signal: controller.signal })
      if (!response.ok) {
        throw new Error(`La API del backtest respondió ${response.status}`)
      }
      const payload = (await response.json()) as BacktestResult
      if (!mounted.current) return
      setBacktest(payload)
      setBacktestStatus('ready')
      backtestLoaded.current = true
    } catch (caught) {
      if (!mounted.current) return
      setBacktestError(
        caught instanceof DOMException && caught.name === 'AbortError'
          ? 'El backtest tardó más de 5 minutos.'
          : caught instanceof Error
            ? caught.message
            : 'No se pudo calcular el backtest.',
      )
      setBacktestStatus('error')
      backtestLoaded.current = false
    } finally {
      window.clearTimeout(timeout)
      backtestLoading.current = false
    }
  }, [])

  const value = useMemo(
    () => ({
      data,
      status,
      error,
      refreshing,
      lastFetched,
      refresh,
      backtest,
      backtestStatus,
      backtestError,
      loadBacktest,
    }),
    [
      data,
      status,
      error,
      refreshing,
      lastFetched,
      refresh,
      backtest,
      backtestStatus,
      backtestError,
      loadBacktest,
    ],
  )

  return <DashboardContext.Provider value={value}>{children}</DashboardContext.Provider>
}

export function useDashboard() {
  const context = useContext(DashboardContext)
  if (!context) {
    throw new Error('useDashboard debe usarse dentro de DashboardProvider.')
  }
  return context
}
