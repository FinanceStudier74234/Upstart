/**
 * UPST Intelligence Platform - Probability & Scenario Engine
 * Displays probability-weighted bull/base/bear paths and key scenario analysis
 */
import React, { useState } from 'react'
import { clsx } from 'clsx'
import {
  RadialBarChart, RadialBar, PieChart, Pie, Cell,
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip,
  ResponsiveContainer, Legend
} from 'recharts'
import {
  useProbabilityForecasts, useAllScores, useRecommendation, useQuote
} from '../../hooks/useUpstData'

const CHART_STYLE = {
  contentStyle: { background: '#0f1526', border: '1px solid #1e2d4d', borderRadius: '8px' },
  tick: { fill: '#4a5578', fontSize: 10 },
}

const TIMEFRAMES = ['1d', '1w', '1m', '3m', '6m', '12m'] as const
type Timeframe = typeof TIMEFRAMES[number]

const TIMEFRAME_LABELS: Record<Timeframe, string> = {
  '1d': '1 Day', '1w': '1 Week', '1m': '1 Month',
  '3m': '3 Months', '6m': '6 Months', '12m': '12 Months'
}

const ProbBar: React.FC<{ label: string; pct: number; color: string; price: number }> = ({ label, pct, color, price }) => (
  <div className="space-y-1">
    <div className="flex justify-between text-xs">
      <span className="font-semibold" style={{ color }}>{label}</span>
      <span className="font-mono text-text-primary">{pct.toFixed(0)}%  ·  ${price.toFixed(2)}</span>
    </div>
    <div className="h-2 bg-background-primary rounded-full overflow-hidden">
      <div
        className="h-full rounded-full transition-all duration-500"
        style={{ width: `${pct}%`, background: color }}
      />
    </div>
  </div>
)

export const ProbabilityEngine: React.FC = () => {
  const [selectedTf, setSelectedTf] = useState<Timeframe>('1m')
  const { data: forecasts } = useProbabilityForecasts()
  const { data: scores } = useAllScores()
  const { data: decision } = useRecommendation()
  const { data: quote } = useQuote()

  const spot = quote?.price || 68.43
  const composite = scores?.composite || {}
  const allForecasts = forecasts || []

  // Find selected timeframe forecast
  const selectedForecast = allForecasts.find((f: any) => f.timeframe === selectedTf)

  // Build chart data for all timeframes
  const chartData = allForecasts.map((f: any) => ({
    tf: f.timeframe,
    bull: f.bull_probability,
    base: f.base_probability,
    bear: f.bear_probability,
  }))

  // Pie data for selected timeframe
  const pieData = selectedForecast ? [
    { name: 'Bull', value: selectedForecast.bull_probability, color: '#10b981' },
    { name: 'Base', value: selectedForecast.base_probability, color: '#2563eb' },
    { name: 'Bear', value: selectedForecast.bear_probability, color: '#ef4444' },
  ] : []

  const getRecColor = (rec: string) => {
    if (rec?.includes('buy') || rec === 'strong_buy') return 'text-accent-green'
    if (rec?.includes('sell') || rec === 'avoid') return 'text-accent-red'
    return 'text-accent-yellow'
  }

  return (
    <div className="space-y-4 animate-fade-in">
      <h2 className="text-sm font-semibold text-text-secondary uppercase tracking-wider">Probability & Scenario Engine</h2>

      {/* Composite Summary */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <div className="card text-center">
          <div className="text-xs text-text-muted">Composite Score</div>
          <div className={clsx('text-3xl font-bold font-mono',
            (composite.score || 0) >= 65 ? 'text-accent-green' :
            (composite.score || 0) >= 50 ? 'text-accent-cyan' :
            (composite.score || 0) >= 35 ? 'text-accent-yellow' : 'text-accent-red'
          )}>
            {composite.score?.toFixed(0) ?? '—'}
          </div>
          <div className="text-xs text-text-muted">/100 · Grade {composite.grade || '—'}</div>
        </div>
        <div className="card text-center">
          <div className="text-xs text-text-muted">Recommendation</div>
          <div className={clsx('text-sm font-bold uppercase mt-2', getRecColor(composite.recommendation || ''))}>
            {composite.recommendation?.replace(/_/g, ' ') || '—'}
          </div>
        </div>
        <div className="card text-center">
          <div className="text-xs text-text-muted">Conviction</div>
          <div className="font-mono font-bold text-text-primary text-lg mt-1">
            {decision?.conviction || '—'}
          </div>
        </div>
        <div className="card text-center">
          <div className="text-xs text-text-muted">Spot Price</div>
          <div className="font-mono font-bold text-text-primary text-xl mt-1">${spot.toFixed(2)}</div>
        </div>
      </div>

      {/* Probability Distribution Chart - all timeframes */}
      {chartData.length > 0 && (
        <div className="card">
          <div className="card-header">Probability Distribution Across Timeframes</div>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={chartData} margin={{ top: 5, right: 5, bottom: 5, left: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e2d4d" />
              <XAxis dataKey="tf" tick={CHART_STYLE.tick} />
              <YAxis tick={CHART_STYLE.tick} tickFormatter={v => `${v}%`} domain={[0, 100]} />
              <Tooltip
                contentStyle={CHART_STYLE.contentStyle}
                formatter={(v: any, name: string) => [`${Number(v).toFixed(0)}%`, name]}
              />
              <Legend wrapperStyle={{ fontSize: 10, color: '#4a5578' }} />
              <Bar dataKey="bull" name="Bull %" stackId="a" fill="#10b981" />
              <Bar dataKey="base" name="Base %" stackId="a" fill="#2563eb" />
              <Bar dataKey="bear" name="Bear %" stackId="a" fill="#ef4444" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* Timeframe selector + detail */}
      <div className="card">
        <div className="flex gap-1 mb-4 flex-wrap">
          {TIMEFRAMES.map(tf => (
            <button
              key={tf}
              onClick={() => setSelectedTf(tf)}
              className={clsx(
                'px-3 py-1.5 text-xs rounded-lg transition-all',
                selectedTf === tf
                  ? 'bg-accent-blue text-white'
                  : 'text-text-muted hover:text-text-primary hover:bg-background-hover'
              )}
            >
              {TIMEFRAME_LABELS[tf]}
            </button>
          ))}
        </div>

        {selectedForecast ? (
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-6">
            {/* Probability bars */}
            <div className="space-y-4">
              <div className="card-header">{TIMEFRAME_LABELS[selectedTf]} Probability Breakdown</div>
              <ProbBar label="Bull" pct={selectedForecast.bull_probability} color="#10b981" price={selectedForecast.bull_price_target} />
              <ProbBar label="Base" pct={selectedForecast.base_probability} color="#2563eb" price={selectedForecast.base_price_target} />
              <ProbBar label="Bear" pct={selectedForecast.bear_probability} color="#ef4444" price={selectedForecast.bear_price_target} />

              <div className="grid grid-cols-3 gap-2 mt-2 text-xs text-center">
                {[
                  { label: 'Bull Target', price: selectedForecast.bull_price_target, color: 'text-accent-green' },
                  { label: 'Base Target', price: selectedForecast.base_price_target, color: 'text-accent-blue' },
                  { label: 'Bear Target', price: selectedForecast.bear_price_target, color: 'text-accent-red' },
                ].map(({ label, price, color }) => (
                  <div key={label} className="bg-background-primary rounded-lg p-2">
                    <div className="text-text-muted">{label}</div>
                    <div className={clsx('font-mono font-bold', color)}>
                      ${price?.toFixed(2) ?? '—'}
                    </div>
                    <div className="text-text-muted">
                      {price && spot ? `${((price - spot) / spot * 100).toFixed(0)}%` : '—'}
                    </div>
                  </div>
                ))}
              </div>
            </div>

            {/* Pie chart */}
            <div>
              <div className="card-header">Scenario Weight</div>
              <ResponsiveContainer width="100%" height={180}>
                <PieChart>
                  <Pie
                    data={pieData}
                    cx="50%"
                    cy="50%"
                    innerRadius={50}
                    outerRadius={80}
                    dataKey="value"
                    label={({ name, value }) => `${name} ${value.toFixed(0)}%`}
                    labelLine={false}
                  >
                    {pieData.map((entry, i) => (
                      <Cell key={i} fill={entry.color} />
                    ))}
                  </Pie>
                  <Tooltip
                    contentStyle={CHART_STYLE.contentStyle}
                    formatter={(v: any) => [`${Number(v).toFixed(0)}%`, '']}
                  />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </div>
        ) : (
          <div className="text-center py-8 text-text-muted text-sm">Loading forecast data...</div>
        )}

        {/* Scenario narratives */}
        {selectedForecast && (
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 mt-4">
            {[
              { key: 'bull', label: 'Bull Scenario', text: selectedForecast.bull_scenario, color: '#10b981' },
              { key: 'base', label: 'Base Scenario', text: selectedForecast.base_scenario, color: '#2563eb' },
              { key: 'bear', label: 'Bear Scenario', text: selectedForecast.bear_scenario, color: '#ef4444' },
            ].map(({ key, label, text, color }) => (
              <div
                key={key}
                className="rounded-xl p-3 border text-xs"
                style={{ background: color + '08', borderColor: color + '30' }}
              >
                <div className="font-semibold mb-2" style={{ color }}>{label}</div>
                <p className="text-text-secondary leading-relaxed">{text || 'Loading...'}</p>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Catalysts & Risks */}
      {decision && (
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div className="card">
            <div className="card-header text-accent-green">Key Catalysts (Upside)</div>
            <ul className="space-y-2">
              {(decision.key_catalysts || []).map((c: string, i: number) => (
                <li key={i} className="flex items-start gap-2 text-xs">
                  <span className="text-accent-green mt-0.5">▲</span>
                  <span className="text-text-secondary">{c}</span>
                </li>
              ))}
              {(!decision.key_catalysts || decision.key_catalysts.length === 0) && (
                <li className="text-text-muted text-xs">No catalyst data available</li>
              )}
            </ul>
          </div>

          <div className="card">
            <div className="card-header text-accent-red">Key Risks (Downside)</div>
            <ul className="space-y-2">
              {(decision.key_risks || []).map((r: string, i: number) => (
                <li key={i} className="flex items-start gap-2 text-xs">
                  <span className="text-accent-red mt-0.5">▼</span>
                  <span className="text-text-secondary">{r}</span>
                </li>
              ))}
              {(!decision.key_risks || decision.key_risks.length === 0) && (
                <li className="text-text-muted text-xs">No risk data available</li>
              )}
            </ul>
          </div>
        </div>
      )}

      {/* Score component breakdown */}
      {scores && (
        <div className="card">
          <div className="card-header">Score Component Breakdown</div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            {[
              { label: 'Funding', key: 'funding_strength', weight: '20%' },
              { label: 'Origination', key: 'origination_momentum', weight: '15%' },
              { label: 'Macro', key: 'macro_pressure', weight: '12%' },
              { label: 'Credit', key: 'credit_stress', weight: '10%' },
              { label: 'Valuation', key: 'valuation_attractiveness', weight: '15%' },
              { label: 'Options', key: 'options_sentiment', weight: '12%' },
              { label: 'Technical', key: 'technical_strength', weight: '16%' },
              { label: 'Composite', key: 'composite', weight: '100%' },
            ].map(({ label, key, weight }) => {
              const scoreObj = (scores as any)[key]
              const score = typeof scoreObj === 'object' ? scoreObj?.score : scoreObj
              return (
                <div key={key} className="bg-background-primary rounded-lg p-3 text-center">
                  <div className="text-xs text-text-muted">{label}</div>
                  <div className={clsx('font-mono font-bold text-lg',
                    (score || 0) >= 65 ? 'text-accent-green' :
                    (score || 0) >= 50 ? 'text-accent-cyan' :
                    (score || 0) >= 35 ? 'text-accent-yellow' : 'text-accent-red'
                  )}>
                    {score?.toFixed(0) ?? '—'}
                  </div>
                  <div className="text-xs text-text-muted">{weight} weight</div>
                </div>
              )
            })}
          </div>
        </div>
      )}
    </div>
  )
}

export default ProbabilityEngine
