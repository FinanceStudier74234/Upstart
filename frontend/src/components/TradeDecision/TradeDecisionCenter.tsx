/**
 * UPST Intelligence Platform - Trade Decision Center
 * Shows current recommendation, price levels, probability forecasts, options strategy.
 */
import React, { useState } from 'react'
import { clsx } from 'clsx'
import { BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Cell } from 'recharts'
import { useRecommendation, useProbabilityForecasts, usePriceLevels } from '../../hooks/useUpstData'
import RecommendationBadge from '../common/RecommendationBadge'

const TIMEFRAME_LABELS: Record<string, string> = {
  '1d': '1 Day',
  '1w': '1 Week',
  '1m': '1 Month',
  '3m': '3 Months',
  '6m': '6 Months',
  '12m': '12 Months',
}

export const TradeDecisionCenter: React.FC = () => {
  const { data: decision } = useRecommendation()
  const { data: forecasts } = useProbabilityForecasts()
  const { data: priceLevels } = usePriceLevels()
  const [selectedTF, setSelectedTF] = useState('1m')

  const selectedForecast = forecasts?.forecasts?.[selectedTF]
  const priceData = priceLevels?.price_levels
  const optContext = decision?.options_context

  // Probability chart data
  const probData = Object.entries(forecasts?.forecasts || {}).map(([tf, data]: [string, any]) => ({
    tf: TIMEFRAME_LABELS[tf] || tf,
    bull: data.bull_probability,
    base: data.base_probability,
    bear: data.bear_probability,
  }))

  return (
    <div className="space-y-4 animate-fade-in">
      <h2 className="text-sm font-semibold text-text-secondary uppercase tracking-wider">
        Trade Decision Engine
      </h2>

      {/* Main Recommendation */}
      {decision && (
        <div className="card">
          <div className="flex flex-wrap items-start gap-6">
            <div className="flex-shrink-0">
              <RecommendationBadge
                action={decision.action}
                conviction={decision.conviction}
                confidence={decision.confidence}
                size="lg"
              />
            </div>
            <div className="flex-1 min-w-0">
              <div className="text-xs text-text-muted uppercase tracking-wider mb-2">Full Rationale</div>
              <ol className="space-y-1.5">
                {(decision.rationale || []).map((r: string, i: number) => (
                  <li key={i} className="flex items-start gap-2 text-sm text-text-secondary">
                    <span className="text-accent-blue font-bold flex-shrink-0">{i + 1}.</span>
                    <span>{r}</span>
                  </li>
                ))}
              </ol>
            </div>
          </div>
        </div>
      )}

      {/* Price Levels */}
      {priceData && (
        <div className="card">
          <div className="card-header">Price Level Framework</div>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            {/* Entry Levels */}
            <div className="space-y-2">
              <div className="text-xs text-accent-green uppercase tracking-wider">Entry Zones</div>
              {[
                { label: 'Immediate Entry', price: priceData.entry?.immediate, note: 'Market price' },
                { label: 'Pullback Entry', price: priceData.entry?.pullback_entry, note: 'Key support' },
                { label: 'Deep Entry', price: priceData.entry?.deep_pullback_entry, note: 'Strong support' },
              ].map(({ label, price, note }) => (
                <div key={label} className="flex items-center justify-between bg-background-secondary rounded-lg p-2">
                  <div>
                    <div className="text-xs text-text-muted">{label}</div>
                    <div className="text-xs text-text-muted">{note}</div>
                  </div>
                  <div className="font-mono font-bold text-accent-green text-lg">${price?.toFixed(2)}</div>
                </div>
              ))}
              <div className="bg-accent-green/5 border border-accent-green/20 rounded-lg p-2">
                <div className="text-xs text-text-muted">Accumulation Range</div>
                <div className="font-mono text-sm text-accent-green">
                  ${priceData.entry?.accumulation_range?.[0]?.toFixed(2)} – ${priceData.entry?.accumulation_range?.[1]?.toFixed(2)}
                </div>
              </div>
            </div>

            {/* Targets */}
            <div className="space-y-2">
              <div className="text-xs text-cyan-400 uppercase tracking-wider">Price Targets</div>
              {[
                { label: 'Near-Term Target', price: priceData.targets?.near_term, color: 'text-cyan-400' },
                { label: 'Mid-Term Target', price: priceData.targets?.mid_term, color: 'text-accent-blue' },
                { label: 'Bull Case Target', price: priceData.targets?.bull_case, color: 'text-accent-purple' },
              ].map(({ label, price, color }) => (
                <div key={label} className="flex items-center justify-between bg-background-secondary rounded-lg p-2">
                  <div className="text-xs text-text-muted">{label}</div>
                  <div className={clsx('font-mono font-bold text-lg', color)}>${price?.toFixed(2)}</div>
                </div>
              ))}
              {priceData.targets?.max_pain_magnet && (
                <div className="bg-accent-yellow/5 border border-accent-yellow/20 rounded-lg p-2 text-center">
                  <div className="text-xs text-text-muted">Max Pain Magnet</div>
                  <div className="font-mono text-sm text-accent-yellow">${priceData.targets.max_pain_magnet?.toFixed(2)}</div>
                </div>
              )}
            </div>

            {/* Risk Management */}
            <div className="space-y-2">
              <div className="text-xs text-accent-red uppercase tracking-wider">Risk Management</div>
              {[
                { label: 'Aggressive Stop', price: priceData.risk_management?.stop_aggressive, note: '1.5x ATR' },
                { label: 'Standard Stop', price: priceData.risk_management?.stop_standard, note: '2.5x ATR' },
              ].map(({ label, price, note }) => (
                <div key={label} className="flex items-center justify-between bg-accent-red/5 border border-accent-red/20 rounded-lg p-2">
                  <div>
                    <div className="text-xs text-text-muted">{label}</div>
                    <div className="text-xs text-text-muted">{note}</div>
                  </div>
                  <div className="font-mono font-bold text-accent-red text-lg">${price?.toFixed(2)}</div>
                </div>
              ))}
              <div className="grid grid-cols-2 gap-2">
                <div className="bg-background-secondary rounded-lg p-2 text-center">
                  <div className="text-xs text-text-muted">ATR</div>
                  <div className="font-mono text-sm text-accent-yellow">${priceData.risk_management?.atr?.toFixed(2)}</div>
                </div>
                <div className="bg-background-secondary rounded-lg p-2 text-center">
                  <div className="text-xs text-text-muted">R/R (Near)</div>
                  <div className={clsx('font-mono text-sm font-bold', (priceData.risk_reward?.to_near_target || 0) >= 2 ? 'text-accent-green' : 'text-accent-yellow')}>
                    {priceData.risk_reward?.to_near_target?.toFixed(1)}:1
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Probability Forecasts */}
      <div className="card">
        <div className="card-header">Bull / Base / Bear Probability Forecasts</div>

        {/* Chart */}
        <ResponsiveContainer width="100%" height={200}>
          <BarChart data={probData} margin={{ top: 5, right: 5, bottom: 5, left: -20 }}>
            <CartesianGrid strokeDasharray="3 3" stroke="#1e2d4d" />
            <XAxis dataKey="tf" tick={{ fill: '#4a5578', fontSize: 10 }} />
            <YAxis tick={{ fill: '#4a5578', fontSize: 10 }} tickFormatter={v => `${v}%`} />
            <Tooltip
              contentStyle={{ background: '#0f1526', border: '1px solid #1e2d4d', borderRadius: '8px' }}
              formatter={(v: any) => `${v.toFixed(1)}%`}
            />
            <Bar dataKey="bull" name="Bull" fill="#10b981" />
            <Bar dataKey="base" name="Base" fill="#2563eb" />
            <Bar dataKey="bear" name="Bear" fill="#ef4444" />
          </BarChart>
        </ResponsiveContainer>

        {/* Timeframe selector */}
        <div className="flex gap-1 mt-3 flex-wrap">
          {Object.entries(TIMEFRAME_LABELS).map(([key, label]) => (
            <button
              key={key}
              onClick={() => setSelectedTF(key)}
              className={clsx(
                'px-2 py-1 text-xs rounded transition-all',
                selectedTF === key ? 'bg-accent-blue text-white' : 'text-text-muted hover:bg-background-hover'
              )}
            >
              {label}
            </button>
          ))}
        </div>

        {/* Selected timeframe detail */}
        {selectedForecast && (
          <div className="mt-4 grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div className="bg-accent-green/10 border border-accent-green/20 rounded-xl p-3">
              <div className="text-xs text-accent-green uppercase mb-1">Bull Case</div>
              <div className="text-2xl font-bold font-mono text-accent-green">
                {selectedForecast.bull_probability?.toFixed(0)}%
              </div>
              <div className="text-lg font-mono text-accent-green">${selectedForecast.bull_price?.toFixed(2)}</div>
              <div className="text-xs text-text-muted mt-2">{selectedForecast.bull_scenario}</div>
            </div>
            <div className="bg-accent-blue/10 border border-accent-blue/20 rounded-xl p-3">
              <div className="text-xs text-accent-blue uppercase mb-1">Base Case</div>
              <div className="text-2xl font-bold font-mono text-accent-blue">
                {selectedForecast.base_probability?.toFixed(0)}%
              </div>
              <div className="text-lg font-mono text-text-primary">${selectedForecast.base_price?.toFixed(2)}</div>
              <div className="text-xs text-text-muted mt-2">{selectedForecast.base_scenario}</div>
            </div>
            <div className="bg-accent-red/10 border border-accent-red/20 rounded-xl p-3">
              <div className="text-xs text-accent-red uppercase mb-1">Bear Case</div>
              <div className="text-2xl font-bold font-mono text-accent-red">
                {selectedForecast.bear_probability?.toFixed(0)}%
              </div>
              <div className="text-lg font-mono text-accent-red">${selectedForecast.bear_price?.toFixed(2)}</div>
              <div className="text-xs text-text-muted mt-2">{selectedForecast.bear_scenario}</div>
            </div>
          </div>
        )}

        {/* IV-implied move for selected TF */}
        {selectedForecast?.iv_implied_em_pct && (
          <div className="mt-3 text-xs text-text-muted text-center">
            Options market implies ±{selectedForecast.iv_implied_em_pct?.toFixed(1)}% move for {TIMEFRAME_LABELS[selectedTF]}
          </div>
        )}
      </div>

      {/* Options Strategy */}
      {optContext && (
        <div className="card">
          <div className="card-header">Options Strategy Recommendation</div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <div className="text-sm font-semibold text-text-primary mb-1">Strategy</div>
              <div className="text-sm text-text-secondary">{optContext.directional_strategy}</div>
              <div className="mt-2 flex items-center gap-2">
                <span className="text-xs text-text-muted">Preferred:</span>
                <span className="badge badge-neutral">{optContext.preferred_structure?.replace(/_/g, ' ')}</span>
              </div>
              <div className="mt-3 text-xs text-text-muted uppercase tracking-wider mb-1">Key Notes</div>
              <ul className="space-y-1">
                {(optContext.notes || []).map((note: string, i: number) => (
                  <li key={i} className="text-xs text-text-secondary flex items-start gap-1">
                    <span className="text-accent-blue">›</span> {note}
                  </li>
                ))}
              </ul>
            </div>
            <div>
              <div className="text-xs text-text-muted mb-2">IV Environment</div>
              <div className="space-y-1 text-sm">
                <div className="flex justify-between">
                  <span className="text-text-muted">IV Rank</span>
                  <span className={clsx('font-mono', (optContext.iv_environment?.rank || 50) > 70 ? 'text-accent-red' : (optContext.iv_environment?.rank || 50) < 30 ? 'text-accent-green' : 'text-accent-yellow')}>
                    {optContext.iv_environment?.rank?.toFixed(0)}%
                  </span>
                </div>
                <div className="flex justify-between">
                  <span className="text-text-muted">Signal</span>
                  <span className="capitalize">{optContext.iv_environment?.signal?.replace(/_/g, ' ')}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-text-muted">Expected Move (1M)</span>
                  <span className="font-mono">±${optContext.iv_environment?.expected_move_1m?.toFixed(2)}</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Catalysts & Risks */}
      {forecasts && (
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div className="card border-accent-green/20">
            <div className="text-xs text-accent-green uppercase tracking-wider mb-3">Key Catalysts</div>
            <ul className="space-y-2">
              {(forecasts.key_catalysts || []).map((c: string, i: number) => (
                <li key={i} className="flex items-start gap-2 text-sm text-text-secondary">
                  <span className="text-accent-green flex-shrink-0 font-bold">+</span>
                  <span>{c}</span>
                </li>
              ))}
            </ul>
          </div>
          <div className="card border-accent-red/20">
            <div className="text-xs text-accent-red uppercase tracking-wider mb-3">Key Risks</div>
            <ul className="space-y-2">
              {(forecasts.key_risks || []).map((r: string, i: number) => (
                <li key={i} className="flex items-start gap-2 text-sm text-text-secondary">
                  <span className="text-accent-red flex-shrink-0 font-bold">−</span>
                  <span>{r}</span>
                </li>
              ))}
            </ul>
          </div>
        </div>
      )}
    </div>
  )
}

export default TradeDecisionCenter
