/**
 * UPST Intelligence Platform - Origination Momentum Engine
 * Displays origination volume trends, forecasts, and momentum analysis
 */
import React, { useState } from 'react'
import { clsx } from 'clsx'
import {
  BarChart, Bar, LineChart, Line, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, Legend, ReferenceLine, ComposedChart, Area
} from 'recharts'
import { useOriginationHistory, useAllScores } from '../../hooks/useUpstData'

const CHART_STYLE = {
  contentStyle: { background: '#0f1526', border: '1px solid #1e2d4d', borderRadius: '8px' },
  tick: { fill: '#4a5578', fontSize: 10 },
}

// Historical UPST origination data (quarterly, $M)
const QUARTERLY_DATA = [
  { period: 'Q1-22', volume_m: 4503, loans: 321000 },
  { period: 'Q2-22', volume_m: 3317, loans: 245000 },
  { period: 'Q3-22', volume_m: 1736, loans: 131000 },
  { period: 'Q4-22', volume_m: 909,  loans: 73000  },
  { period: 'Q1-23', volume_m: 1052, loans: 88000  },
  { period: 'Q2-23', volume_m: 1189, loans: 99000  },
  { period: 'Q3-23', volume_m: 1352, loans: 112000 },
  { period: 'Q4-23', volume_m: 1320, loans: 108000 },
  { period: 'Q1-24', volume_m: 1504, loans: 124000 },
  { period: 'Q2-24', volume_m: 1582, loans: 131000 },
  { period: 'Q3-24', volume_m: 1583, loans: 129000 },
  { period: 'Q4-24', volume_m: 1800, loans: 145000 },
]

// Compute YoY growth
const withGrowth = QUARTERLY_DATA.map((d, i) => {
  const yoyIdx = i - 4
  const yoy = yoyIdx >= 0
    ? ((d.volume_m - QUARTERLY_DATA[yoyIdx].volume_m) / QUARTERLY_DATA[yoyIdx].volume_m) * 100
    : null
  const qoqIdx = i - 1
  const qoq = qoqIdx >= 0
    ? ((d.volume_m - QUARTERLY_DATA[qoqIdx].volume_m) / QUARTERLY_DATA[qoqIdx].volume_m) * 100
    : null
  return { ...d, yoy_growth: yoy, qoq_growth: qoq }
})

const SCENARIOS = {
  bull: { label: 'Bull Case', color: '#10b981', growth: [0.40, 0.35, 0.30, 0.25] },
  base: { label: 'Base Case', color: '#2563eb', growth: [0.20, 0.18, 0.15, 0.12] },
  bear: { label: 'Bear Case', color: '#ef4444', growth: [0.05, 0.02, -0.03, -0.05] },
}

const buildForecast = (baseVol: number) => {
  const quarters = ['Q1-25', 'Q2-25', 'Q3-25', 'Q4-25']
  return quarters.map((period, i) => {
    const prev = i === 0 ? baseVol : null
    const result: any = { period }
    for (const [key, s] of Object.entries(SCENARIOS)) {
      let vol = baseVol
      for (let j = 0; j <= i; j++) {
        vol = vol * (1 + s.growth[j] / 4)
      }
      result[key] = Math.round(vol)
    }
    return result
  })
}

export const OriginationEngine: React.FC = () => {
  const { data: origData } = useOriginationHistory()
  const { data: scores } = useAllScores()
  const [selectedView, setSelectedView] = useState<'volume' | 'growth' | 'forecast'>('volume')

  const momentumScore = scores?.origination_momentum?.score ?? 0
  const latestQuarter = QUARTERLY_DATA[QUARTERLY_DATA.length - 1]
  const prevQuarter = QUARTERLY_DATA[QUARTERLY_DATA.length - 2]
  const yearAgoQuarter = QUARTERLY_DATA[QUARTERLY_DATA.length - 5]
  const forecastData = buildForecast(latestQuarter.volume_m)
  const ttm = QUARTERLY_DATA.slice(-4).reduce((s, d) => s + d.volume_m, 0)
  const prevTtm = QUARTERLY_DATA.slice(-8, -4).reduce((s, d) => s + d.volume_m, 0)
  const ttmGrowth = ((ttm - prevTtm) / prevTtm) * 100

  const qoqGrowth = ((latestQuarter.volume_m - prevQuarter.volume_m) / prevQuarter.volume_m) * 100
  const yoyGrowth = ((latestQuarter.volume_m - yearAgoQuarter.volume_m) / yearAgoQuarter.volume_m) * 100

  const getMomentumClass = (score: number) =>
    score >= 65 ? 'text-accent-green' :
    score >= 50 ? 'text-accent-cyan' :
    score >= 35 ? 'text-accent-yellow' : 'text-accent-red'

  const tabs = [
    { id: 'volume', label: 'Volume History' },
    { id: 'growth', label: 'Growth Rates' },
    { id: 'forecast', label: 'Scenarios' },
  ] as const

  return (
    <div className="space-y-4 animate-fade-in">
      <h2 className="text-sm font-semibold text-text-secondary uppercase tracking-wider">Origination Momentum Engine</h2>

      {/* Key Metrics */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <div className="card text-center">
          <div className="text-xs text-text-muted">Momentum Score</div>
          <div className={clsx('text-3xl font-bold font-mono', getMomentumClass(momentumScore))}>
            {momentumScore.toFixed(0)}
          </div>
          <div className="text-xs text-text-muted">/100</div>
        </div>
        <div className="card text-center">
          <div className="text-xs text-text-muted">Latest Quarter ({latestQuarter.period})</div>
          <div className="font-mono font-bold text-text-primary text-xl">${latestQuarter.volume_m.toLocaleString()}M</div>
          <div className="text-xs text-text-muted">{latestQuarter.loans.toLocaleString()} loans</div>
        </div>
        <div className="card text-center">
          <div className="text-xs text-text-muted">TTM Volume</div>
          <div className="font-mono font-bold text-text-primary text-xl">${(ttm / 1000).toFixed(2)}B</div>
          <div className={clsx('text-xs font-mono', ttmGrowth > 0 ? 'text-accent-green' : 'text-accent-red')}>
            {ttmGrowth > 0 ? '+' : ''}{ttmGrowth.toFixed(1)}% vs prior TTM
          </div>
        </div>
        <div className="card text-center">
          <div className="text-xs text-text-muted">Growth Acceleration</div>
          <div className={clsx('font-mono font-bold text-xl', qoqGrowth > 0 ? 'text-accent-green' : 'text-accent-red')}>
            {qoqGrowth > 0 ? '+' : ''}{qoqGrowth.toFixed(1)}%
          </div>
          <div className="text-xs text-text-muted">QoQ latest</div>
        </div>
      </div>

      {/* QoQ / YoY side by side */}
      <div className="grid grid-cols-2 gap-3">
        <div className="card">
          <div className="text-xs text-text-muted mb-1">Year-over-Year Growth</div>
          <div className={clsx('text-2xl font-bold font-mono', yoyGrowth > 0 ? 'text-accent-green' : 'text-accent-red')}>
            {yoyGrowth > 0 ? '+' : ''}{yoyGrowth.toFixed(1)}%
          </div>
          <div className="text-xs text-text-muted mt-1">{latestQuarter.period} vs {yearAgoQuarter.period}</div>
        </div>
        <div className="card">
          <div className="text-xs text-text-muted mb-1">Quarter-over-Quarter</div>
          <div className={clsx('text-2xl font-bold font-mono', qoqGrowth > 0 ? 'text-accent-green' : 'text-accent-red')}>
            {qoqGrowth > 0 ? '+' : ''}{qoqGrowth.toFixed(1)}%
          </div>
          <div className="text-xs text-text-muted mt-1">{latestQuarter.period} vs {prevQuarter.period}</div>
        </div>
      </div>

      {/* Chart tabs */}
      <div className="card">
        <div className="flex gap-1 mb-4">
          {tabs.map(t => (
            <button
              key={t.id}
              onClick={() => setSelectedView(t.id)}
              className={clsx(
                'px-3 py-1.5 text-xs rounded-lg transition-all',
                selectedView === t.id
                  ? 'bg-accent-blue text-white'
                  : 'text-text-muted hover:text-text-primary hover:bg-background-hover'
              )}
            >
              {t.label}
            </button>
          ))}
        </div>

        {selectedView === 'volume' && (
          <>
            <div className="card-header">Quarterly Origination Volume ($M)</div>
            <ResponsiveContainer width="100%" height={240}>
              <ComposedChart data={withGrowth} margin={{ top: 5, right: 5, bottom: 5, left: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e2d4d" />
                <XAxis dataKey="period" tick={CHART_STYLE.tick} />
                <YAxis tick={CHART_STYLE.tick} tickFormatter={v => `$${v}`} />
                <Tooltip
                  contentStyle={CHART_STYLE.contentStyle}
                  formatter={(v: any, name: string) => [
                    name === 'Volume $M' ? `$${Number(v).toLocaleString()}M` : `${Number(v).toLocaleString()}`,
                    name
                  ]}
                />
                <Legend wrapperStyle={{ fontSize: 10, color: '#4a5578' }} />
                <Bar dataKey="volume_m" name="Volume $M" fill="#2563eb" />
              </ComposedChart>
            </ResponsiveContainer>
          </>
        )}

        {selectedView === 'growth' && (
          <>
            <div className="card-header">YoY & QoQ Growth Rates (%)</div>
            <ResponsiveContainer width="100%" height={240}>
              <LineChart data={withGrowth.filter(d => d.yoy_growth !== null)} margin={{ top: 5, right: 5, bottom: 5, left: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e2d4d" />
                <XAxis dataKey="period" tick={CHART_STYLE.tick} />
                <YAxis tick={CHART_STYLE.tick} tickFormatter={v => `${v.toFixed(0)}%`} />
                <Tooltip
                  contentStyle={CHART_STYLE.contentStyle}
                  formatter={(v: any, name: string) => [`${Number(v).toFixed(1)}%`, name]}
                />
                <Legend wrapperStyle={{ fontSize: 10, color: '#4a5578' }} />
                <ReferenceLine y={0} stroke="#4a5578" strokeDasharray="4 4" />
                <Line type="monotone" dataKey="yoy_growth" name="YoY Growth %" stroke="#10b981" strokeWidth={2} dot={{ r: 3 }} />
                <Line type="monotone" dataKey="qoq_growth" name="QoQ Growth %" stroke="#06b6d4" strokeWidth={2} dot={{ r: 3 }} strokeDasharray="5 5" />
              </LineChart>
            </ResponsiveContainer>
          </>
        )}

        {selectedView === 'forecast' && (
          <>
            <div className="card-header">2025 Volume Scenarios (from ${latestQuarter.volume_m}M Q4-24 base)</div>
            <ResponsiveContainer width="100%" height={240}>
              <BarChart data={forecastData} margin={{ top: 5, right: 5, bottom: 5, left: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1e2d4d" />
                <XAxis dataKey="period" tick={CHART_STYLE.tick} />
                <YAxis tick={CHART_STYLE.tick} tickFormatter={v => `$${v}`} />
                <Tooltip
                  contentStyle={CHART_STYLE.contentStyle}
                  formatter={(v: any, name: string) => [`$${Number(v).toLocaleString()}M`, name]}
                />
                <Legend wrapperStyle={{ fontSize: 10, color: '#4a5578' }} />
                <Bar dataKey="bull" name="Bull Case" fill="#10b981" />
                <Bar dataKey="base" name="Base Case" fill="#2563eb" />
                <Bar dataKey="bear" name="Bear Case" fill="#ef4444" />
              </BarChart>
            </ResponsiveContainer>
            {/* Scenario assumptions */}
            <div className="grid grid-cols-3 gap-2 mt-3 text-xs">
              {Object.entries(SCENARIOS).map(([key, s]) => (
                <div key={key} className="rounded-lg p-2" style={{ background: s.color + '10', border: `1px solid ${s.color}30` }}>
                  <div className="font-semibold mb-1" style={{ color: s.color }}>{s.label}</div>
                  <div className="text-text-muted">Annual growth assumption: {(s.growth.reduce((a, b) => a + b, 0) * 100).toFixed(0)}%</div>
                </div>
              ))}
            </div>
          </>
        )}
      </div>

      {/* Quarterly History Table */}
      <div className="card">
        <div className="card-header">Quarterly History Detail</div>
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead>
              <tr className="border-b border-border-default">
                {['Period', 'Volume ($M)', 'Loans', 'QoQ %', 'YoY %'].map(h => (
                  <th key={h} className="text-left py-2 px-3 text-text-muted">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {[...withGrowth].reverse().map((row, i) => (
                <tr key={i} className={clsx(
                  'border-b border-border-default/40',
                  i === 0 ? 'bg-accent-blue/5 font-semibold' : 'hover:bg-background-hover'
                )}>
                  <td className="py-2 px-3 font-mono text-text-primary">{row.period}</td>
                  <td className="py-2 px-3 font-mono">${row.volume_m.toLocaleString()}</td>
                  <td className="py-2 px-3 font-mono">{row.loans.toLocaleString()}</td>
                  <td className={clsx('py-2 px-3 font-mono',
                    row.qoq_growth == null ? 'text-text-muted' :
                    row.qoq_growth > 0 ? 'text-accent-green' : 'text-accent-red'
                  )}>
                    {row.qoq_growth != null ? `${row.qoq_growth > 0 ? '+' : ''}${row.qoq_growth.toFixed(1)}%` : '—'}
                  </td>
                  <td className={clsx('py-2 px-3 font-mono',
                    row.yoy_growth == null ? 'text-text-muted' :
                    row.yoy_growth > 0 ? 'text-accent-green' : 'text-accent-red'
                  )}>
                    {row.yoy_growth != null ? `${row.yoy_growth > 0 ? '+' : ''}${row.yoy_growth.toFixed(1)}%` : '—'}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Momentum Assessment */}
      <div className="card">
        <div className="card-header">Momentum Assessment</div>
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
          <div className="space-y-2">
            <div className="text-text-muted font-semibold uppercase tracking-wider">Trend Signals</div>
            {[
              { label: 'Multi-quarter growth trend', ok: yoyGrowth > 30 },
              { label: 'Positive QoQ acceleration', ok: qoqGrowth > 0 },
              { label: 'Above Q1-2023 trough', ok: latestQuarter.volume_m > 1052 },
              { label: 'TTM growth positive', ok: ttmGrowth > 0 },
            ].map(({ label, ok }) => (
              <div key={label} className="flex items-center gap-2">
                <span className={clsx('w-2 h-2 rounded-full', ok ? 'bg-accent-green' : 'bg-accent-red')} />
                <span className={ok ? 'text-text-primary' : 'text-text-muted'}>{label}</span>
              </div>
            ))}
          </div>
          <div className="space-y-2">
            <div className="text-text-muted font-semibold uppercase tracking-wider">Context</div>
            <p className="text-text-secondary leading-relaxed">
              UPST origination volume peaked at <span className="text-accent-green font-mono">$4.5B</span> in Q1-2022 before collapsing
              80% through Q4-2022 due to the rate hiking cycle. The current recovery from the {' '}
              <span className="font-mono">$909M</span> trough shows consistent sequential growth.
              Recovery to peak levels requires continued funding expansion and macro stabilization.
            </p>
          </div>
        </div>
      </div>
    </div>
  )
}

export default OriginationEngine
