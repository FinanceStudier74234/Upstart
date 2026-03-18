/**
 * UPST Intelligence Platform - Macro & Credit Center
 * Displays Fed rates, credit conditions, yield curve, and UPST macro impact
 */
import React from 'react'
import { clsx } from 'clsx'
import {
  LineChart, Line, BarChart, Bar, XAxis, YAxis, CartesianGrid,
  Tooltip, ResponsiveContainer, ReferenceLine, Legend
} from 'recharts'
import { useMacroSnapshot, useMacroImpact } from '../../hooks/useUpstData'

const CHART_STYLE = {
  contentStyle: { background: '#0f1526', border: '1px solid #1e2d4d', borderRadius: '8px' },
  tick: { fill: '#4a5578', fontSize: 10 },
}

type RateRow = { label: string; value: string | number | null; note?: string; color?: string }

const RateTable: React.FC<{ rows: RateRow[] }> = ({ rows }) => (
  <table className="w-full text-xs">
    <tbody>
      {rows.map((r, i) => (
        <tr key={i} className="border-b border-border-default/40 last:border-0">
          <td className="py-1.5 px-2 text-text-muted">{r.label}</td>
          <td className={clsx('py-1.5 px-2 font-mono font-bold text-right', r.color || 'text-text-primary')}>
            {r.value !== null && r.value !== undefined ? r.value : '—'}
          </td>
          {r.note && <td className="py-1.5 px-2 text-text-muted text-right">{r.note}</td>}
        </tr>
      ))}
    </tbody>
  </table>
)

export const MacroCenter: React.FC = () => {
  const { data: macro } = useMacroSnapshot()
  const { data: impact } = useMacroImpact()

  const rateEnv = macro?.rate_environment || {}
  const creditEnv = macro?.credit_environment || {}
  const consumerEnv = macro?.consumer_environment || {}
  const yieldCurve = macro?.yield_curve || {}
  const macroScore = macro?.upst_macro_score || {}

  // Build rate scenario chart data
  const rateScenarios = impact?.rate_scenarios || []

  // Build yield curve data
  const yieldData = [
    { tenor: '2Y', yield: yieldCurve.dgs2 },
    { tenor: '5Y', yield: yieldCurve.dgs5 },
    { tenor: '10Y', yield: yieldCurve.dgs10 },
    { tenor: '30Y', yield: yieldCurve.dgs30 },
  ].filter(d => d.yield != null)

  const getScoreColor = (score: number) =>
    score >= 65 ? 'text-accent-green' :
    score >= 50 ? 'text-accent-cyan' :
    score >= 35 ? 'text-accent-yellow' :
    'text-accent-red'

  const getEnvBadge = (label: string) => {
    const lower = label?.toLowerCase() || ''
    if (lower.includes('favorable') || lower.includes('positive') || lower.includes('strong') || lower.includes('cutting'))
      return 'bg-accent-green/20 text-accent-green'
    if (lower.includes('neutral') || lower.includes('stable') || lower.includes('mixed'))
      return 'bg-accent-yellow/20 text-accent-yellow'
    return 'bg-accent-red/20 text-accent-red'
  }

  return (
    <div className="space-y-4 animate-fade-in">
      <h2 className="text-sm font-semibold text-text-secondary uppercase tracking-wider">Macro & Credit Center</h2>

      {/* Macro Score + Environment Overview */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <div className="card text-center">
          <div className="text-xs text-text-muted mb-1">UPST Macro Score</div>
          <div className={clsx('text-3xl font-bold font-mono', getScoreColor(macroScore.score || 0))}>
            {macroScore.score?.toFixed(0) ?? '—'}
          </div>
          <div className="text-xs text-text-muted mt-1">/100</div>
        </div>
        <div className="card text-center">
          <div className="text-xs text-text-muted mb-1">Rate Environment</div>
          <div className={clsx('text-xs font-bold px-2 py-1 rounded-lg inline-block mt-1', getEnvBadge(rateEnv.classification || ''))}>
            {rateEnv.classification || '—'}
          </div>
        </div>
        <div className="card text-center">
          <div className="text-xs text-text-muted mb-1">Credit Stress</div>
          <div className={clsx('text-xs font-bold px-2 py-1 rounded-lg inline-block mt-1', getEnvBadge(creditEnv.stress_level || ''))}>
            {creditEnv.stress_level || '—'}
          </div>
        </div>
        <div className="card text-center">
          <div className="text-xs text-text-muted mb-1">Consumer Health</div>
          <div className={clsx('text-xs font-bold px-2 py-1 rounded-lg inline-block mt-1', getEnvBadge(consumerEnv.health_classification || ''))}>
            {consumerEnv.health_classification || '—'}
          </div>
        </div>
      </div>

      {/* Rates + Credit side by side */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        {/* Interest Rates */}
        <div className="card">
          <div className="card-header">Interest Rates</div>
          <RateTable rows={[
            { label: 'Fed Funds Rate', value: rateEnv.fed_funds != null ? `${rateEnv.fed_funds?.toFixed(2)}%` : null },
            { label: '2Y Treasury', value: yieldCurve.dgs2 != null ? `${yieldCurve.dgs2?.toFixed(2)}%` : null },
            { label: '10Y Treasury', value: yieldCurve.dgs10 != null ? `${yieldCurve.dgs10?.toFixed(2)}%` : null },
            {
              label: 'Yield Curve (2Y-10Y)',
              value: yieldCurve.spread_2_10 != null ? `${yieldCurve.spread_2_10?.toFixed(0)}bps` : null,
              color: (yieldCurve.spread_2_10 || 0) < 0 ? 'text-accent-red' : 'text-accent-green',
              note: yieldCurve.is_inverted ? '⚠ Inverted' : 'Normal'
            },
            { label: 'Rate Change Outlook', value: rateEnv.outlook || null, color: 'text-accent-cyan' },
            { label: 'Cuts Expected', value: rateEnv.cuts_expected != null ? `${rateEnv.cuts_expected} cuts` : null },
          ]} />
        </div>

        {/* Credit Conditions */}
        <div className="card">
          <div className="card-header">Credit Conditions</div>
          <RateTable rows={[
            {
              label: 'HY Spread (OAS)',
              value: creditEnv.hy_spread != null ? `${creditEnv.hy_spread?.toFixed(0)}bps` : null,
              color: (creditEnv.hy_spread || 0) > 500 ? 'text-accent-red' : (creditEnv.hy_spread || 0) > 350 ? 'text-accent-yellow' : 'text-accent-green',
            },
            {
              label: 'Stress Level',
              value: creditEnv.stress_level || null,
              color: (creditEnv.stress_level || '').includes('low') ? 'text-accent-green' : 'text-accent-yellow',
            },
            { label: 'Unemployment Rate', value: consumerEnv.unemployment != null ? `${consumerEnv.unemployment?.toFixed(1)}%` : null },
            { label: 'Consumer Sentiment', value: consumerEnv.sentiment_index != null ? consumerEnv.sentiment_index?.toFixed(1) : null },
            { label: 'Delinquencies', value: creditEnv.delinquency_rate != null ? `${creditEnv.delinquency_rate?.toFixed(2)}%` : null },
            { label: 'Financial Stress', value: creditEnv.financial_stress != null ? creditEnv.financial_stress?.toFixed(2) : null },
          ]} />
        </div>
      </div>

      {/* Yield Curve Chart */}
      {yieldData.length > 0 && (
        <div className="card">
          <div className="card-header">Treasury Yield Curve</div>
          <ResponsiveContainer width="100%" height={180}>
            <LineChart data={yieldData} margin={{ top: 5, right: 5, bottom: 5, left: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e2d4d" />
              <XAxis dataKey="tenor" tick={CHART_STYLE.tick} />
              <YAxis tick={CHART_STYLE.tick} tickFormatter={v => `${v}%`} domain={['auto', 'auto']} />
              <Tooltip
                contentStyle={CHART_STYLE.contentStyle}
                formatter={(v: any) => [`${Number(v).toFixed(2)}%`, 'Yield']}
              />
              <Line
                type="monotone"
                dataKey="yield"
                stroke="#2563eb"
                strokeWidth={2}
                dot={{ fill: '#2563eb', r: 4 }}
              />
            </LineChart>
          </ResponsiveContainer>
          {yieldCurve.is_inverted && (
            <div className="mt-2 text-xs text-accent-red bg-accent-red/10 px-3 py-1.5 rounded-lg">
              ⚠ Yield curve is inverted — historically a recession signal. Monitor for normalization which typically precedes rate cuts.
            </div>
          )}
        </div>
      )}

      {/* Rate Scenario Impact */}
      {rateScenarios.length > 0 && (
        <div className="card">
          <div className="card-header">Rate Change → UPST Impact Scenarios</div>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={rateScenarios} margin={{ top: 5, right: 5, bottom: 5, left: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e2d4d" />
              <XAxis dataKey="label" tick={CHART_STYLE.tick} />
              <YAxis tick={CHART_STYLE.tick} tickFormatter={v => `${v}%`} />
              <Tooltip
                contentStyle={CHART_STYLE.contentStyle}
                formatter={(v: any, name: string) => [`${Number(v).toFixed(1)}%`, name]}
              />
              <Legend wrapperStyle={{ fontSize: 10, color: '#4a5578' }} />
              <Bar dataKey="origination_impact_pct" name="Origination Impact" fill="#06b6d4" />
              <Bar dataKey="combined_price_impact_pct" name="Price Impact" fill="#2563eb" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* UPST Macro Impact Analysis */}
      {impact?.analysis && (
        <div className="card">
          <div className="card-header">UPST-Specific Macro Impact Analysis</div>
          <div className="space-y-3">
            {impact.analysis.map((item: any, i: number) => (
              <div key={i} className={clsx(
                'rounded-lg p-3 border text-xs',
                item.impact === 'positive' ? 'bg-accent-green/5 border-accent-green/20' :
                item.impact === 'negative' ? 'bg-accent-red/5 border-accent-red/20' :
                'bg-accent-yellow/5 border-accent-yellow/20'
              )}>
                <div className={clsx('font-semibold mb-1',
                  item.impact === 'positive' ? 'text-accent-green' :
                  item.impact === 'negative' ? 'text-accent-red' : 'text-accent-yellow'
                )}>
                  {item.factor}
                </div>
                <div className="text-text-secondary">{item.description}</div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Key Macro Indicators Grid */}
      <div className="card">
        <div className="card-header">Key Macro Indicators</div>
        <div className="grid grid-cols-2 sm:grid-cols-3 gap-3">
          {[
            { label: 'CPI YoY', value: macro?.cpi_yoy != null ? `${macro.cpi_yoy?.toFixed(1)}%` : '—', note: 'Inflation' },
            { label: 'Core PCE', value: macro?.core_pce != null ? `${macro.core_pce?.toFixed(1)}%` : '—', note: 'Fed Target' },
            { label: 'Real GDP Growth', value: macro?.gdp_growth != null ? `${macro.gdp_growth?.toFixed(1)}%` : '—', note: 'Annual' },
            { label: 'Consumer Savings', value: macro?.savings_rate != null ? `${macro.savings_rate?.toFixed(1)}%` : '—', note: 'Rate' },
            { label: 'Credit Card Del.', value: macro?.cc_delinquency != null ? `${macro.cc_delinquency?.toFixed(2)}%` : '—', note: '90+ days' },
            { label: 'Auto Loan Del.', value: macro?.auto_delinquency != null ? `${macro.auto_delinquency?.toFixed(2)}%` : '—', note: '90+ days' },
          ].map(({ label, value, note }) => (
            <div key={label} className="bg-background-primary rounded-lg p-3">
              <div className="text-xs text-text-muted">{label}</div>
              <div className="font-mono font-bold text-text-primary">{value}</div>
              <div className="text-xs text-text-muted">{note}</div>
            </div>
          ))}
        </div>
      </div>

      {/* No data fallback */}
      {!macro && (
        <div className="card text-center py-8 text-text-muted text-sm">
          Loading macro data... (fallback data active)
        </div>
      )}
    </div>
  )
}

export default MacroCenter
