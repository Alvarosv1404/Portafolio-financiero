import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import type { BacktestResult } from '../data/types'

const strategyColors: Record<string, string> = {
  bajo_riesgo: '#34d399',
  moderado: '#38bdf8',
  ideal: '#a78bfa',
  riesgoso: '#fbbf24',
  total: '#f472b6',
  spy: '#fb7185',
  equal_weight: '#2dd4bf',
}

function percentage(value: number) {
  return `${(value * 100).toFixed(2)}%`
}

export function BacktestPanel({ result }: { result: BacktestResult }) {
  return (
    <>
      <section className="panel chart-panel">
        <div className="panel-head">
          <div>
            <span className="panel-kicker">Valor acumulado</span>
            <h3>Perfiles frente a benchmarks</h3>
          </div>
          <span className="panel-note">
            Ventana {result.settings.window} días · rebalanceo cada{' '}
            {result.settings.rebalanceMonths} mes(es) · costo{' '}
            {percentage(result.settings.transactionCost)} · rotación = volumen negociado
          </span>
        </div>
        <div className="chart-wrap">
          <ResponsiveContainer width="100%" height={360}>
            <LineChart data={result.series} margin={{ top: 12, right: 12, left: 0, bottom: 0 }}>
              <CartesianGrid
                strokeDasharray="3 3"
                stroke="rgba(148, 163, 184, 0.12)"
                vertical={false}
              />
              <XAxis
                dataKey="date"
                minTickGap={28}
                tick={{ fill: '#8b9bb4', fontSize: 10 }}
                axisLine={false}
                tickLine={false}
              />
              <YAxis
                domain={['auto', 'auto']}
                tick={{ fill: '#8b9bb4', fontSize: 10 }}
                axisLine={false}
                tickLine={false}
                tickFormatter={(value) => Number(value).toFixed(0)}
              />
              <Tooltip
                contentStyle={{
                  background: '#0b1220',
                  border: '1px solid rgba(148, 163, 184, 0.2)',
                  borderRadius: 12,
                  color: '#e2e8f0',
                  fontSize: 12,
                }}
                formatter={(value) => [`${Number(value).toFixed(2)}`, 'Valor']}
              />
              <Legend
                iconType="circle"
                iconSize={8}
                wrapperStyle={{ fontSize: 11, color: '#94a3b8', paddingTop: 12 }}
              />
              {result.strategies.map((strategy) => (
                <Line
                  key={strategy.key}
                  type="monotone"
                  dataKey={strategy.key}
                  name={strategy.name}
                  stroke={strategyColors[strategy.key] ?? '#94a3b8'}
                  strokeWidth={strategy.key === 'ideal' ? 2.4 : 1.8}
                  dot={false}
                  activeDot={{ r: 4 }}
                  isAnimationActive={false}
                />
              ))}
            </LineChart>
          </ResponsiveContainer>
        </div>
      </section>

      <section className="panel">
        <div className="panel-head">
          <div>
            <span className="panel-kicker">Comparación</span>
            <h3>Métricas fuera de muestra</h3>
          </div>
          <span className="panel-note">
            {result.settings.start} a {result.settings.end}
          </span>
        </div>
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Estrategia</th>
                <th className="num">Retorno anual</th>
                <th className="num">Volatilidad</th>
                <th className="num">Sharpe</th>
                <th className="num">Máx. drawdown</th>
                <th className="num">Rotación</th>
              </tr>
            </thead>
            <tbody>
              {result.strategies.map((strategy) => (
                <tr key={strategy.key}>
                  <td>{strategy.name}</td>
                  <td className="num">{percentage(strategy.annualizedReturn)}</td>
                  <td className="num">{percentage(strategy.volatility)}</td>
                  <td className="num">{strategy.sharpe.toFixed(2)}</td>
                  <td className="num negative">{percentage(strategy.maxDrawdown)}</td>
                  <td className="num">{percentage(strategy.turnover)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </>
  )
}
