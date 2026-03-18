/**
 * UPST Intelligence Platform - Valuation Engine
 */
import React from 'react'
import { clsx } from 'clsx'
import { BarChart, Bar, LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from 'recharts'
import { useValuationScenarios, usePeerMultiples, useRatesSensitivity, useOriginationHistory } from '../../hooks/useUpstData'

export const ValuationEngine: React.FC = () => {
  const { data: valuation } = useValuationScenarios()
  const { data: peers } = usePeerMultiples()
  const { data: rates } = useRatesSensitivity()
  const { data: origination } = useOriginationHistory()

  const current = valuation?.current
  const scenarios = valuation?.scenarios

  return (
    <div className="space-y-4 animate-fade-in">
      <h2 className="text-sm font-semibold text-text-secondary uppercase tracking-wider">Valuation Engine</h2>

      {/* Current Multiples */}
      {current && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          {[
            { label: 'P/S Ratio', value: current.ps_ratio?.toFixed(2) + 'x' },
            { label: 'EV/Revenue', value: current.ev_revenue_multiple?.toFixed(2) + 'x' },
            { label: 'Market Cap', value: `$${(current.market_cap_m / 1000)?.toFixed(2)}B` },
            { label: 'Cash', value: `$${current.cash_m?.toFixed(0)}M` },
          ].map(({ label, value }) => (
            <div key={label} className="card text-center">
              <div className="text-xs text-text-muted">{label}</div>
              <div className="font-mono text-xl font-bold text-text-primary">{value}</div>
            </div>
          ))}
        </div>
      )}

      {/* Scenario Targets */}
      <div className="card">
        <div className="card-header">3-Year Price Target Matrix</div>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          {['bull', 'base', 'bear'].map(scenario => {
            const s = scenarios?.[scenario]
            return s ? (
              <div key={scenario} className={clsx(
                'rounded-xl p-4 border',
                scenario === 'bull' ? 'bg-accent-green/5 border-accent-green/20' :
                scenario === 'bear' ? 'bg-accent-red/5 border-accent-red/20' :
                'bg-accent-blue/5 border-accent-blue/20'
              )}>
                <div className={clsx('text-xs uppercase tracking-wider mb-2',
                  scenario === 'bull' ? 'text-accent-green' :
                  scenario === 'bear' ? 'text-accent-red' : 'text-accent-blue'
                )}>
                  {s.label}
                </div>
                <div className={clsx('text-3xl font-bold font-mono mb-1',
                  scenario === 'bull' ? 'text-accent-green' :
                  scenario === 'bear' ? 'text-accent-red' : 'text-accent-blue'
                )}>
                  ${s.target_price?.toFixed(2)}
                </div>
                <div className={clsx('text-lg font-mono mb-2',
                  s.upside_pct > 0 ? 'text-accent-green' : 'text-accent-red'
                )}>
                  {s.upside_pct > 0 ? '+' : ''}{s.upside_pct?.toFixed(0)}%
                </div>
                <div className="text-xs text-text-muted mb-2">{s.description}</div>
                <div className="space-y-1 text-xs">
                  <div className="flex justify-between">
                    <span className="text-text-muted">Rev Y1:</span>
                    <span className="font-mono">${s.revenue_yr1_m?.toFixed(0)}M</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-text-muted">Rev Y3:</span>
                    <span className="font-mono">${s.revenue_yr3_m?.toFixed(0)}M</span>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-text-muted">Exit Multiple:</span>
                    <span className="font-mono">{s.target_ev_rev_multiple}x EV/Rev</span>
                  </div>
                </div>
              </div>
            ) : null
          })}
        </div>
      </div>

      {/* Origination History */}
      {origination?.history && (
        <div className="card">
          <div className="card-header">Origination Volume History ($M)</div>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart data={origination.history} margin={{ top: 5, right: 5, bottom: 5, left: 0 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e2d4d" />
              <XAxis dataKey="period" tick={{ fill: '#4a5578', fontSize: 10 }} />
              <YAxis tick={{ fill: '#4a5578', fontSize: 10 }} tickFormatter={v => `$${v}`} />
              <Tooltip
                contentStyle={{ background: '#0f1526', border: '1px solid #1e2d4d', borderRadius: '8px' }}
                formatter={(v: any) => [`$${v}M`, 'Volume']}
              />
              <Bar dataKey="volume_m" fill="#2563eb" name="Origination $M" />
            </BarChart>
          </ResponsiveContainer>
          <div className="grid grid-cols-3 gap-3 mt-3">
            <div className="text-center">
              <div className="text-xs text-text-muted">Latest Quarter</div>
              <div className="font-mono font-bold text-accent-blue">${origination.latest_quarter_volume_m?.toFixed(0)}M</div>
            </div>
            <div className="text-center">
              <div className="text-xs text-text-muted">YoY Growth</div>
              <div className={clsx('font-mono font-bold', (origination.yoy_growth_pct || 0) > 0 ? 'text-accent-green' : 'text-accent-red')}>
                {(origination.yoy_growth_pct || 0) > 0 ? '+' : ''}{origination.yoy_growth_pct?.toFixed(1)}%
              </div>
            </div>
            <div className="text-center">
              <div className="text-xs text-text-muted">QoQ Growth</div>
              <div className={clsx('font-mono font-bold', (origination.qoq_growth_pct || 0) > 0 ? 'text-accent-green' : 'text-accent-red')}>
                {(origination.qoq_growth_pct || 0) > 0 ? '+' : ''}{origination.qoq_growth_pct?.toFixed(1)}%
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Rates Sensitivity */}
      {rates?.scenarios && (
        <div className="card">
          <div className="card-header">Rate Change Sensitivity (UPST Price Impact)</div>
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="border-b border-border-default">
                  {['Rate Change', 'Origination Impact', 'Multiple Change', 'Combined Impact', 'Implied Price'].map(h => (
                    <th key={h} className="text-left py-2 px-3 text-text-muted">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {rates.scenarios.map((s: any, i: number) => (
                  <tr key={i} className={clsx('border-b border-border-default/50', s.rate_change_bps === 0 ? 'bg-background-hover' : '')}>
                    <td className="py-2 px-3 font-mono font-bold">{s.label}</td>
                    <td className={clsx('py-2 px-3 font-mono', s.origination_impact_pct > 0 ? 'text-accent-green' : 'text-accent-red')}>
                      {s.origination_impact_pct > 0 ? '+' : ''}{s.origination_impact_pct?.toFixed(1)}%
                    </td>
                    <td className={clsx('py-2 px-3 font-mono', s.multiple_change_pct > 0 ? 'text-accent-green' : 'text-accent-red')}>
                      {s.multiple_change_pct > 0 ? '+' : ''}{s.multiple_change_pct?.toFixed(1)}%
                    </td>
                    <td className={clsx('py-2 px-3 font-mono font-bold', s.combined_price_impact_pct > 0 ? 'text-accent-green' : 'text-accent-red')}>
                      {s.combined_price_impact_pct > 0 ? '+' : ''}{s.combined_price_impact_pct?.toFixed(1)}%
                    </td>
                    <td className="py-2 px-3 font-mono text-text-primary">${s.implied_price?.toFixed(2)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Peer Comparison */}
      {peers?.peers && (
        <div className="card">
          <div className="card-header">Peer Multiple Comparison</div>
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="border-b border-border-default">
                  {['Company', 'EV/Revenue', 'P/S Ratio', 'Growth Rate', 'EV/Rev vs UPST'].map(h => (
                    <th key={h} className="text-left py-2 px-3 text-text-muted">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {peers.peers.map((p: any, i: number) => (
                  <tr key={i} className={clsx(
                    'border-b border-border-default/50',
                    p.ticker === 'UPST' ? 'bg-accent-blue/5 font-bold' : 'hover:bg-background-hover'
                  )}>
                    <td className="py-2 px-3">
                      <span className="text-text-primary">{p.ticker}</span>
                      <span className="text-text-muted ml-2">{p.name}</span>
                    </td>
                    <td className="py-2 px-3 font-mono">{p.ev_revenue?.toFixed(2)}x</td>
                    <td className="py-2 px-3 font-mono">{p.ps_ratio?.toFixed(2)}x</td>
                    <td className="py-2 px-3 font-mono">{p.growth_rate_pct ? `${p.growth_rate_pct?.toFixed(0)}%` : '—'}</td>
                    <td className={clsx('py-2 px-3 font-mono', p.ev_rev_premium_vs_upst > 0 ? 'text-accent-red' : p.ev_rev_premium_vs_upst < 0 ? 'text-accent-green' : 'text-text-muted')}>
                      {p.ev_rev_premium_vs_upst > 0 ? '+' : ''}{p.ev_rev_premium_vs_upst?.toFixed(2)}x
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  )
}

export default ValuationEngine
