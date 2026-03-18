/**
 * UPST Intelligence Platform - Options Command Center
 * Full options analytics: chain, max pain, IV, GEX, trade ideas, unusual activity.
 */
import React, { useState } from 'react'
import { clsx } from 'clsx'
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Legend } from 'recharts'
import { useOptionsAnalysis, useUnusualActivity, useMaxPain, useExpectedMove } from '../../hooks/useUpstData'
import { UnusualActivity } from '../../types'

const SentimentColors: Record<string, string> = {
  strongly_bullish: 'text-accent-green',
  bullish: 'text-accent-green',
  mildly_bullish: 'text-cyan-400',
  neutral: 'text-text-muted',
  mildly_bearish: 'text-orange-400',
  bearish: 'text-accent-red',
  strongly_bearish: 'text-accent-red',
}

export const OptionsCenter: React.FC = () => {
  const [activeTab, setActiveTab] = useState('overview')
  const { data: analysis } = useOptionsAnalysis()
  const { data: unusual } = useUnusualActivity()
  const { data: maxPain } = useMaxPain()
  const { data: expectedMove } = useExpectedMove()

  const pc = analysis?.put_call_metrics
  const iv = analysis?.iv_metrics
  const gex = analysis?.gamma_exposure
  const trades = analysis?.trade_recommendations
  const squeeze = analysis?.squeeze_risk

  const tabs = ['overview', 'oi-heatmap', 'trade-ideas', 'unusual', 'iv-structure']

  return (
    <div className="space-y-4 animate-fade-in">
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-semibold text-text-secondary uppercase tracking-wider">
          Options Command Center
        </h2>
        <div className="text-xs text-text-muted">
          Spot: ${analysis?.spot?.toFixed(2) || '—'} · {analysis?.timestamp?.slice(11, 19) || ''} UTC
        </div>
      </div>

      {/* Tab Navigation */}
      <div className="flex gap-1 border-b border-border-default">
        {tabs.map(t => (
          <button
            key={t}
            onClick={() => setActiveTab(t)}
            className={clsx('tab capitalize', activeTab === t && 'tab-active')}
          >
            {t.replace(/-/g, ' ')}
          </button>
        ))}
      </div>

      {/* ── OVERVIEW ── */}
      {activeTab === 'overview' && (
        <div className="space-y-4">
          {/* Key Metrics Row */}
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
            <div className="card text-center">
              <div className="text-xs text-text-muted mb-1">P/C Ratio (Vol)</div>
              <div className={clsx('font-mono text-xl font-bold', (pc?.pc_ratio_volume || 1) < 0.8 ? 'text-accent-green' : (pc?.pc_ratio_volume || 1) > 1.2 ? 'text-accent-red' : 'text-accent-yellow')}>
                {pc?.pc_ratio_volume?.toFixed(2) || '—'}
              </div>
              <div className={clsx('text-xs', SentimentColors[pc?.options_sentiment || 'neutral'])}>
                {pc?.options_sentiment?.replace(/_/g, ' ')}
              </div>
            </div>

            <div className="card text-center">
              <div className="text-xs text-text-muted mb-1">P/C Ratio (OI)</div>
              <div className={clsx('font-mono text-xl font-bold', (pc?.pc_ratio_oi || 1) < 0.8 ? 'text-accent-green' : 'text-accent-red')}>
                {pc?.pc_ratio_oi?.toFixed(2) || '—'}
              </div>
            </div>

            <div className="card text-center">
              <div className="text-xs text-text-muted mb-1">IV Rank</div>
              <div className={clsx('font-mono text-xl font-bold', (iv?.iv_rank || 50) > 70 ? 'text-accent-red' : (iv?.iv_rank || 50) < 30 ? 'text-accent-green' : 'text-accent-yellow')}>
                {iv?.iv_rank?.toFixed(0) || '—'}%
              </div>
              <div className="text-xs text-text-muted">{iv?.premium_signal?.replace(/_/g, ' ')}</div>
            </div>

            <div className="card text-center">
              <div className="text-xs text-text-muted mb-1">Avg IV</div>
              <div className="font-mono text-xl font-bold text-accent-purple">
                {iv?.avg_iv?.toFixed(1) || '—'}%
              </div>
              <div className="text-xs text-text-muted">Skew: {iv?.iv_skew?.toFixed(1) || '—'}%</div>
            </div>

            <div className="card text-center">
              <div className="text-xs text-text-muted mb-1">Max Pain</div>
              <div className="font-mono text-xl font-bold text-accent-yellow">
                ${analysis?.max_pain?.max_pain?.toFixed(0) || '—'}
              </div>
              <div className="text-xs text-text-muted">
                {analysis?.max_pain?.distance_from_spot_pct?.toFixed(1) || '—'}% from spot
              </div>
            </div>

            <div className="card text-center">
              <div className="text-xs text-text-muted mb-1">GEX</div>
              <div className={clsx('font-mono text-xl font-bold', gex?.market_stabilizing ? 'text-accent-green' : 'text-accent-red')}>
                {gex?.net_gex ? (gex.net_gex / 1e6).toFixed(1) + 'M' : '—'}
              </div>
              <div className="text-xs text-text-muted">{gex?.dealer_positioning?.replace(/_/g, ' ')}</div>
            </div>
          </div>

          {/* Expected Move */}
          {expectedMove && (
            <div className="card">
              <div className="card-header">Expected Move (Options-Implied)</div>
              <div className="grid grid-cols-2 gap-6">
                <div>
                  <div className="text-xs text-text-muted mb-2">1-Week Expected Move</div>
                  <div className="text-3xl font-bold font-mono text-accent-blue">
                    ±${expectedMove.expected_move_1w?.toFixed(2)}
                  </div>
                  <div className="text-sm text-text-muted">
                    ±{expectedMove.expected_move_1w_pct?.toFixed(1)}% from current
                  </div>
                  <div className="text-xs text-text-muted mt-1">
                    Range: ${((expectedMove as any).spot - expectedMove.expected_move_1w)?.toFixed(2)} - ${((expectedMove as any).spot + expectedMove.expected_move_1w)?.toFixed(2)}
                  </div>
                </div>
                <div>
                  <div className="text-xs text-text-muted mb-2">1-Month Expected Move</div>
                  <div className="text-3xl font-bold font-mono text-accent-purple">
                    ±${expectedMove.expected_move_1m?.toFixed(2)}
                  </div>
                  <div className="text-sm text-text-muted">
                    ±{expectedMove.expected_move_1m_pct?.toFixed(1)}% from current
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Call/Put Walls */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="card border-accent-green/20">
              <div className="text-xs text-accent-green uppercase tracking-wider mb-2">Call Wall</div>
              <div className="font-mono text-2xl font-bold text-accent-green">
                ${pc?.call_wall_strike?.toFixed(0) || '—'}
              </div>
              <div className="text-xs text-text-muted mt-1">Highest call open interest strike</div>
              <div className="mt-2 text-xs">
                Top OI strikes: {(pc?.top_call_oi_strikes || []).map((s: any) => `$${s}`).join(', ')}
              </div>
            </div>
            <div className="card border-accent-red/20">
              <div className="text-xs text-accent-red uppercase tracking-wider mb-2">Put Wall</div>
              <div className="font-mono text-2xl font-bold text-accent-red">
                ${pc?.put_wall_strike?.toFixed(0) || '—'}
              </div>
              <div className="text-xs text-text-muted mt-1">Highest put open interest strike</div>
              <div className="mt-2 text-xs">
                Top OI strikes: {(pc?.top_put_oi_strikes || []).map((s: any) => `$${s}`).join(', ')}
              </div>
            </div>
          </div>

          {/* Squeeze Risk */}
          {squeeze && (
            <div className={clsx(
              'card border',
              squeeze.squeeze_level === 'extreme' ? 'border-accent-red/40 bg-accent-red/5' :
              squeeze.squeeze_level === 'high' ? 'border-accent-yellow/30' : 'border-border-default'
            )}>
              <div className="card-header">Squeeze Risk Monitor</div>
              <div className="flex items-center gap-4">
                <div className="text-center">
                  <div className={clsx(
                    'text-3xl font-bold font-mono',
                    squeeze.squeeze_level === 'extreme' ? 'text-accent-red' :
                    squeeze.squeeze_level === 'high' ? 'text-accent-yellow' :
                    squeeze.squeeze_level === 'moderate' ? 'text-cyan-400' : 'text-accent-green'
                  )}>
                    {squeeze.squeeze_score}
                  </div>
                  <div className="text-xs text-text-muted">Squeeze Score</div>
                </div>
                <div className="flex-1">
                  <div className="text-sm font-semibold capitalize text-text-primary mb-1">
                    {squeeze.squeeze_level} squeeze risk
                  </div>
                  <div className="grid grid-cols-2 gap-1 text-xs">
                    {Object.entries(squeeze.conditions || {}).map(([k, v]) => (
                      <div key={k} className="flex items-center gap-1">
                        <span className={v ? 'text-accent-yellow' : 'text-text-muted'}>●</span>
                        <span className="text-text-muted">{k.replace(/_/g, ' ')}</span>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* Flow Bias */}
          <div className="card">
            <div className="card-header">Options Flow Summary</div>
            <div className="flex items-center gap-4">
              <div className={clsx(
                'text-2xl font-bold capitalize',
                analysis?.flow_bias === 'bullish' ? 'text-accent-green' :
                analysis?.flow_bias === 'bearish' ? 'text-accent-red' : 'text-accent-yellow'
              )}>
                {analysis?.flow_bias || 'neutral'}
              </div>
              <div className="flex-1 grid grid-cols-2 gap-2 text-sm">
                <div className="flex justify-between">
                  <span className="text-text-muted">Call Volume</span>
                  <span className="font-mono text-accent-green">{(pc?.total_call_volume || 0).toLocaleString()}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-text-muted">Put Volume</span>
                  <span className="font-mono text-accent-red">{(pc?.total_put_volume || 0).toLocaleString()}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-text-muted">Call OI</span>
                  <span className="font-mono text-accent-green">{(pc?.total_call_oi || 0).toLocaleString()}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-text-muted">Put OI</span>
                  <span className="font-mono text-accent-red">{(pc?.total_put_oi || 0).toLocaleString()}</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* ── OI HEATMAP ── */}
      {activeTab === 'oi-heatmap' && (
        <div className="card">
          <div className="card-header">Open Interest by Strike</div>
          <ResponsiveContainer width="100%" height={400}>
            <BarChart
              data={analysis?.oi_heatmap || []}
              margin={{ top: 5, right: 5, bottom: 5, left: 5 }}
            >
              <CartesianGrid strokeDasharray="3 3" stroke="#1e2d4d" />
              <XAxis dataKey="strike" tick={{ fill: '#4a5578', fontSize: 10 }} tickFormatter={v => `$${v}`} />
              <YAxis tick={{ fill: '#4a5578', fontSize: 10 }} tickFormatter={v => `${(v/1000).toFixed(0)}k`} />
              <Tooltip
                contentStyle={{ background: '#0f1526', border: '1px solid #1e2d4d', borderRadius: '8px' }}
                formatter={(v: any) => v.toLocaleString()}
              />
              <Legend />
              <Bar dataKey="call_oi" name="Call OI" fill="#10b981" opacity={0.8} />
              <Bar dataKey="put_oi" name="Put OI" fill="#ef4444" opacity={0.8} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}

      {/* ── TRADE IDEAS ── */}
      {activeTab === 'trade-ideas' && (
        <div className="space-y-4">
          {/* Best Calls */}
          <div className="card">
            <div className="text-xs text-accent-green uppercase tracking-wider mb-3">Best Call Setups</div>
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="border-b border-border-default">
                    {['Strike', 'Exp', 'Mark', 'Breakeven', 'BE Move%', 'Delta', 'IV%', 'Days', 'Prob%', 'Risk/Contract', 'Conv.'].map(h => (
                      <th key={h} className="text-left py-2 px-2 text-text-muted">{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {(trades?.best_calls || []).map((t: any, i: number) => (
                    <tr key={i} className="border-b border-border-default/50 hover:bg-background-hover">
                      <td className="py-2 px-2 font-mono text-accent-green">${t.strike}</td>
                      <td className="py-2 px-2 text-text-secondary">{t.expiration?.slice(5)}</td>
                      <td className="py-2 px-2 font-mono">${t.mark?.toFixed(2)}</td>
                      <td className="py-2 px-2 font-mono">${t.breakeven?.toFixed(2)}</td>
                      <td className="py-2 px-2 font-mono">{t.breakeven_pct_move?.toFixed(1)}%</td>
                      <td className="py-2 px-2 font-mono">{t.delta?.toFixed(2)}</td>
                      <td className="py-2 px-2 font-mono">{t.iv_pct?.toFixed(0)}%</td>
                      <td className="py-2 px-2">{t.days_to_expiry}d</td>
                      <td className="py-2 px-2 font-mono">{t.prob_profit?.toFixed(0)}%</td>
                      <td className="py-2 px-2 font-mono">${t.risk_per_contract}</td>
                      <td className="py-2 px-2">
                        <span className={clsx('badge', t.conviction === 'high' ? 'badge-bullish' : 'badge-neutral')}>
                          {t.conviction}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Best Puts */}
          <div className="card">
            <div className="text-xs text-accent-red uppercase tracking-wider mb-3">Best Put Setups</div>
            <div className="overflow-x-auto">
              <table className="w-full text-xs">
                <thead>
                  <tr className="border-b border-border-default">
                    {['Strike', 'Exp', 'Mark', 'Breakeven', 'BE Move%', 'Delta', 'IV%', 'Days', 'Prob%', 'Risk/Contract', 'Conv.'].map(h => (
                      <th key={h} className="text-left py-2 px-2 text-text-muted">{h}</th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  {(trades?.best_puts || []).map((t: any, i: number) => (
                    <tr key={i} className="border-b border-border-default/50 hover:bg-background-hover">
                      <td className="py-2 px-2 font-mono text-accent-red">${t.strike}</td>
                      <td className="py-2 px-2 text-text-secondary">{t.expiration?.slice(5)}</td>
                      <td className="py-2 px-2 font-mono">${t.mark?.toFixed(2)}</td>
                      <td className="py-2 px-2 font-mono">${t.breakeven?.toFixed(2)}</td>
                      <td className="py-2 px-2 font-mono">{t.breakeven_pct_move?.toFixed(1)}%</td>
                      <td className="py-2 px-2 font-mono">{t.delta?.toFixed(2)}</td>
                      <td className="py-2 px-2 font-mono">{t.iv_pct?.toFixed(0)}%</td>
                      <td className="py-2 px-2">{t.days_to_expiry}d</td>
                      <td className="py-2 px-2 font-mono">{t.prob_profit?.toFixed(0)}%</td>
                      <td className="py-2 px-2 font-mono">${t.risk_per_contract}</td>
                      <td className="py-2 px-2">
                        <span className={clsx('badge', t.conviction === 'high' ? 'badge-bearish' : 'badge-neutral')}>
                          {t.conviction}
                        </span>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Spreads */}
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="card">
              <div className="text-xs text-accent-green uppercase tracking-wider mb-3">Bull Call Spreads</div>
              {(trades?.best_bull_spreads || []).map((s: any, i: number) => (
                <div key={i} className="border border-border-default rounded-lg p-3 mb-2">
                  <div className="flex justify-between items-center mb-1">
                    <span className="font-mono text-sm">Buy ${s.long_strike} / Sell ${s.short_strike}</span>
                    <span className="text-xs text-text-muted">{s.expiration?.slice(5)} · {s.days_to_expiry}d</span>
                  </div>
                  <div className="grid grid-cols-4 gap-2 text-xs">
                    <div><span className="text-text-muted">Cost:</span> <span className="font-mono">${s.net_debit}</span></div>
                    <div><span className="text-text-muted">Max Gain:</span> <span className="font-mono text-accent-green">${s.max_profit}</span></div>
                    <div><span className="text-text-muted">R/R:</span> <span className="font-mono">{s.risk_reward?.toFixed(1)}x</span></div>
                    <div><span className="text-text-muted">BE:</span> <span className="font-mono">${s.breakeven?.toFixed(2)}</span></div>
                  </div>
                </div>
              ))}
            </div>
            <div className="card">
              <div className="text-xs text-accent-red uppercase tracking-wider mb-3">Bear Put Spreads</div>
              {(trades?.best_bear_spreads || []).map((s: any, i: number) => (
                <div key={i} className="border border-border-default rounded-lg p-3 mb-2">
                  <div className="flex justify-between items-center mb-1">
                    <span className="font-mono text-sm">Buy ${s.long_strike} / Sell ${s.short_strike}</span>
                    <span className="text-xs text-text-muted">{s.expiration?.slice(5)} · {s.days_to_expiry}d</span>
                  </div>
                  <div className="grid grid-cols-4 gap-2 text-xs">
                    <div><span className="text-text-muted">Cost:</span> <span className="font-mono">${s.net_debit}</span></div>
                    <div><span className="text-text-muted">Max Gain:</span> <span className="font-mono text-accent-red">${s.max_profit}</span></div>
                    <div><span className="text-text-muted">R/R:</span> <span className="font-mono">{s.risk_reward?.toFixed(1)}x</span></div>
                    <div><span className="text-text-muted">BE:</span> <span className="font-mono">${s.breakeven?.toFixed(2)}</span></div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* ── UNUSUAL ACTIVITY ── */}
      {activeTab === 'unusual' && (
        <div className="card">
          <div className="card-header">
            Unusual Options Activity
            <span className="ml-2 badge badge-warning">{unusual?.count || 0} signals</span>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-xs">
              <thead>
                <tr className="border-b border-border-default">
                  {['Type', 'Strike', 'Expiry', 'Vol', 'OI', 'Vol/OI', 'IV%', 'Moneyness', 'Premium $', 'Signal', 'Conv.'].map(h => (
                    <th key={h} className="text-left py-2 px-2 text-text-muted">{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {(unusual?.unusual_activity || []).map((u: UnusualActivity, i: number) => (
                  <tr key={i} className={clsx(
                    'border-b border-border-default/50',
                    u.conviction === 'high' ? 'bg-background-hover' : ''
                  )}>
                    <td className="py-2 px-2">
                      <span className={clsx('badge', u.type === 'call' ? 'badge-bullish' : 'badge-bearish')}>
                        {u.type.toUpperCase()}
                      </span>
                    </td>
                    <td className="py-2 px-2 font-mono">${u.strike}</td>
                    <td className="py-2 px-2 text-text-secondary">{u.expiration?.slice(5)}</td>
                    <td className="py-2 px-2 font-mono">{u.volume?.toLocaleString()}</td>
                    <td className="py-2 px-2 font-mono">{u.open_interest?.toLocaleString()}</td>
                    <td className="py-2 px-2 font-mono text-accent-yellow">{u.vol_oi_ratio?.toFixed(2)}x</td>
                    <td className="py-2 px-2 font-mono">{u.implied_volatility?.toFixed(0)}%</td>
                    <td className="py-2 px-2 font-mono">{u.moneyness_pct?.toFixed(1)}%</td>
                    <td className="py-2 px-2 font-mono">${(u.premium_spent / 1000).toFixed(0)}k</td>
                    <td className="py-2 px-2">
                      <span className={clsx('badge', u.signal === 'bullish' ? 'badge-bullish' : 'badge-bearish')}>
                        {u.signal}
                      </span>
                    </td>
                    <td className="py-2 px-2">
                      <span className={clsx('badge', u.conviction === 'high' ? (u.signal === 'bullish' ? 'badge-bullish' : 'badge-bearish') : 'badge-neutral')}>
                        {u.conviction}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* ── IV STRUCTURE ── */}
      {activeTab === 'iv-structure' && (
        <div className="space-y-4">
          <div className="card">
            <div className="card-header">IV Structure</div>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
              <div>
                <div className="text-xs text-text-muted">ATM Call IV</div>
                <div className="text-xl font-mono font-bold text-accent-green">{iv?.atm_call_iv?.toFixed(1) || '—'}%</div>
              </div>
              <div>
                <div className="text-xs text-text-muted">ATM Put IV</div>
                <div className="text-xl font-mono font-bold text-accent-red">{iv?.atm_put_iv?.toFixed(1) || '—'}%</div>
              </div>
              <div>
                <div className="text-xs text-text-muted">IV Skew (Put-Call)</div>
                <div className={clsx('text-xl font-mono font-bold', (iv?.iv_skew || 0) > 5 ? 'text-accent-red' : 'text-accent-green')}>
                  {iv?.iv_skew?.toFixed(1) || '—'}%
                </div>
                <div className="text-xs text-text-muted">Positive = puts more expensive</div>
              </div>
              <div>
                <div className="text-xs text-text-muted">Premium Signal</div>
                <div className={clsx(
                  'text-lg font-bold capitalize',
                  iv?.premium_signal === 'buy_premium' ? 'text-accent-green' :
                  iv?.premium_signal === 'sell_premium' ? 'text-accent-red' : 'text-accent-yellow'
                )}>
                  {iv?.premium_signal?.replace(/_/g, ' ') || '—'}
                </div>
              </div>
            </div>
          </div>

          {/* GEX Analysis */}
          <div className="card">
            <div className="card-header">Gamma Exposure (GEX) Analysis</div>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div>
                <div className="text-xs text-text-muted">Net GEX</div>
                <div className={clsx('text-2xl font-bold font-mono', gex?.market_stabilizing ? 'text-accent-green' : 'text-accent-red')}>
                  ${(( gex?.net_gex || 0) / 1e6).toFixed(1)}M
                </div>
                <div className="text-xs text-text-muted mt-1">
                  {gex?.market_stabilizing ? 'Dealers long gamma → stabilizing' : 'Dealers short gamma → amplifying moves'}
                </div>
              </div>
              <div>
                <div className="text-xs text-text-muted">GEX Flip Level</div>
                <div className="text-2xl font-bold font-mono text-accent-yellow">
                  {gex?.gex_flip_point ? `$${gex.gex_flip_point.toFixed(0)}` : 'N/A'}
                </div>
                <div className="text-xs text-text-muted">Price where dealer behavior flips</div>
              </div>
              <div>
                <div className="text-xs text-text-muted">Dealer Positioning</div>
                <div className={clsx('text-xl font-bold capitalize', gex?.market_stabilizing ? 'text-accent-green' : 'text-accent-red')}>
                  {gex?.dealer_positioning?.replace(/_/g, ' ') || '—'}
                </div>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

export default OptionsCenter
