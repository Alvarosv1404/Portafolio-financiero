import { Area, AreaChart, CartesianGrid, Line, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { Activity, TrendingDown, TrendingUp } from 'lucide-react'
import { KpiCard } from './KpiCard'
import type { PortfolioScenarios } from '../data/types'
import { StatusBadge } from './StatusBadge'

function formatMoney(value: number) {
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    maximumFractionDigits: 0,
  }).format(value)
}

export function ScenarioPanel({ scenarios }: { scenarios: PortfolioScenarios }) {
  const { p05, p50, p95 } = scenarios.percentiles
  const lossProbability = scenarios.probabilityOfLoss * 100

  return (
    <section className="stack">
      <div className="kpi-grid">
        <KpiCard
          label="Pesimista · percentil 5"
          value={formatMoney(p05)}
          icon={TrendingDown}
          tone="rose"
          deltaLabel="valor al horizonte"
          trend="down"
        />
        <KpiCard
          label="Base · percentil 50"
          value={formatMoney(p50)}
          icon={Activity}
          tone="blue"
          deltaLabel="mediana del valor final"
          trend="flat"
        />
        <KpiCard
          label="Optimista · percentil 95"
          value={formatMoney(p95)}
          icon={TrendingUp}
          tone="teal"
          deltaLabel="valor al horizonte"
          trend="up"
        />
        <KpiCard
          label="Probabilidad de pérdida"
          value={`${lossProbability.toFixed(2)}%`}
          icon={TrendingDown}
          tone="amber"
          deltaLabel={`a ${scenarios.horizonDays} días`}
          trend="down"
        />
      </div>

      <section className="panel chart-panel">
        <div className="panel-head">
          <div>
            <span className="panel-kicker">Bootstrap histórico</span>
            <h3>Abanico de escenarios del portafolio</h3>
          </div>
          <StatusBadge tone="info">
            {scenarios.simulations.toLocaleString('es-PE')} simulaciones · base{' '}
            {formatMoney(scenarios.initialValue)}
          </StatusBadge>
        </div>
        <div className="chart-wrap">
          <ResponsiveContainer width="100%" height={280}>
            <AreaChart data={scenarios.fan} margin={{ top: 12, right: 12, left: 0, bottom: 0 }}>
              <defs>
                <linearGradient id="scenarioFan" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#38bdf8" stopOpacity={0.24} />
                  <stop offset="100%" stopColor="#38bdf8" stopOpacity={0.03} />
                </linearGradient>
              </defs>
              <CartesianGrid
                strokeDasharray="3 3"
                stroke="rgba(148, 163, 184, 0.12)"
                vertical={false}
              />
              <XAxis
                dataKey="day"
                tick={{ fill: '#8b9bb4', fontSize: 10 }}
                axisLine={false}
                tickLine={false}
                tickFormatter={(day) => `${day}d`}
              />
              <YAxis
                width={76}
                tick={{ fill: '#8b9bb4', fontSize: 10 }}
                axisLine={false}
                tickLine={false}
                tickFormatter={(value) => `$${Number(value / 1000).toFixed(0)}k`}
              />
              <Tooltip
                contentStyle={{
                  background: '#0b1220',
                  border: '1px solid rgba(148, 163, 184, 0.2)',
                  borderRadius: 12,
                  color: '#e2e8f0',
                  fontSize: 12,
                }}
                labelFormatter={(day) => `Día ${day}`}
                formatter={(value, name) => [formatMoney(Number(value)), String(name)]}
              />
              <Area
                type="monotone"
                dataKey="range"
                name="Rango percentil 5–95"
                stroke="none"
                fill="url(#scenarioFan)"
                isAnimationActive={false}
              />
              <Line
                type="monotone"
                dataKey="p05"
                name="Pesimista · p5"
                stroke="#fb7185"
                strokeWidth={1.4}
                dot={false}
                isAnimationActive={false}
              />
              <Line
                type="monotone"
                dataKey="p50"
                name="Base · p50"
                stroke="#38bdf8"
                strokeWidth={2.2}
                dot={false}
                isAnimationActive={false}
              />
              <Line
                type="monotone"
                dataKey="p95"
                name="Optimista · p95"
                stroke="#34d399"
                strokeWidth={1.4}
                dot={false}
                isAnimationActive={false}
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </section>
    </section>
  )
}
