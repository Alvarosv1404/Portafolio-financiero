import { createContext, useContext } from 'react'
import type { BacktestResult, DashboardData } from './types'

export type DataStatus = 'loading' | 'live' | 'offline'
export type BacktestStatus = 'idle' | 'loading' | 'ready' | 'error'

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

export const DashboardContext = createContext<DashboardContextValue | null>(null)

export function useDashboard() {
  const context = useContext(DashboardContext)
  if (!context) {
    throw new Error('useDashboard debe usarse dentro de DashboardProvider.')
  }
  return context
}
