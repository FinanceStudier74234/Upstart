/**
 * UPST Intelligence Platform - Executive Command Dashboard
 * Top-level view with live price, all scores, recommendation, and key signals.
 */
import React, { useState } from 'react'
import { clsx } from 'clsx'
import { RefreshCw, TrendingUp, TrendingDown, Activity, AlertTriangle, Zap } from 'lucide-react'
import { useDashboard, useAllScores, useRecommendation, useSpecialConditions } from '../../hooks/useUpstData'
import ScoreGauge from '../common/ScoreGauge'
import MetricCard from '../common/MetricCard'
import RecommendationBadge from '../common/RecommendationBadge'
import { formatDistanceToNow } from 'date-fns'

const SCORE_LABELS: Record<string, string> = {
  funding_strength: 'Funding Strength',
  origination_momentum: 'Origination Momentum',
  macro_pressure: 'Macro Pressure',
  credit_stress: 'Credit Health',
  valuation_attractiveness: 'Valuation',
  options_sentiment: 'Options Flow',
  technical_strength: 'Technicals',
}

const getTrendIcon = (regime: string) => {
  if (regime?.includes('uptrend')) return <TrendingUp size={14} className="text-accent-green" />
  if (regime?.includes('downtrend')) return <TrendingDown size={14} className="text-accent-red" />
  return <Activity size={14} className="text-accent-yellow" />
}

const getReturnColor = (val?: number) => {
  if (!val) return 'text-text-muted'
  return val > 0 ? 'text-accent-green' : 'text-accent-red'
}

const formatReturn = (val?: number) => {
  if (val === null || val === undefined) return '—'
  return `${val > 0 ? '+' : ''}${val.toFixed(1)}%`
}

export const ExecutiveDashboard: React.FC = () => {
  const { data: dashboard, isLoading: dashLoading, refetch: refetchDash, dataUpdatedAt } = useDashboard()
  const { data: scores, isLoading: scoresLoading } = useAllScores()
  const { data: decision } = useRecommendation()
  const { data: conditions } = useSpecialConditions()

  const [lastRefresh] = useState(new Date())

  const isLoading = dashLoading || scoresLoading
  const quote = dashboard?.market
  const allScores = scores?.scores || {}
  const composite = scores?.composite || {}
  const tech = dashboard?.technical || {}
  const returns = dashboard?.market?.returns || {}

  return (
    <div className="space-y-4 animate-fade-in">
      {/* ─── Header Bar ─────────────────────────────────────────────────────── */}
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-3">
          <div className="flex flex-col">
            <span className="text-2xl font-bold text-text-primary font-mono">
              UPST
            </span>
            <span className="text-xs text-text-muted">Upstart Holdings · NASDAQ</span>
          </div>
          <div className="h-8 w-px bg-border-default" />
          <div className="flex items-center gap-2">
            <div className="w-2 h-2 rounded-full bg-accent-green animate-pulse" />
            <span className="text-xs text-text-muted">LIVE</span>
          </div>
        </div>
        <button
          onClick={() => refetchDash()}
          className="btn-ghost flex items-center gap-2 text-xs"
        >
          <RefreshCw size={12} />
          <span>Refresh</span>
        </button>
      </div>

      {/* ─── Price Hero ─────────────────────────────────────────────────────── */}
      <div className="card bg-gradient-to-r from-background-card to-background-secondary border-border-default">
        <div className="flex flex-wrap items-start gap-6">
          {/* Live Price */}
          <div className="flex-shrink-0">
            {isLoading ? (
              <div className="loading-shimmer h-12 w-40" />
            ) : (
              <>
                <div className="text-5xl font-bold font-mono text-text-primary">
                  ${(quote?.price || 0).toFixed(2)}
                </div>
                <div className={clsx(
                  'flex items-center gap-1 mt-1 text-lg font-mono font-semibold',
                  (quote?.day_change || 0) >= 0 ? 'text-accent-green' : 'text-accent-red'
                )}>
                  {(quote?.day_change || 0) >= 0 ? <TrendingUp size={18} /> : <TrendingDown size={18} />}
                  {(quote?.day_change || 0) >= 0 ? '+' : ''}{(quote?.day_change || 0).toFixed(2)}
                  <span className="text-base ml-1">
                    ({(quote?.day_change_pct || 0) >= 0 ? '+' : ''}{(quote?.day_change_pct || 0).toFixed(2)}%)
                  </span>
                </div>
                <div className="text-xs text-text-muted mt-0.5">
                  Vol: {((quote?.volume || 0) / 1e6).toFixed(2)}M
                  {quote?.relative_volume && ` (${quote.relative_volume.toFixed(2)}x avg)`}
                </div>
              </>
            )}
          </div>

          {/* Returns Grid */}
          <div className="flex-1 min-w-0">
            <div className="text-xs text-text-muted uppercase tracking-wider mb-2">Performance</div>
            <div className="grid grid-cols-4 lg:grid-cols-7 gap-2">
              {[
                { label: '1D', key: '1d' },
                { label: '5D', key: '5d' },
                { label: '1M', key: '1m' },
                { label: '3M', key: '3m' },
                { label: '6M', key: '6m' },
                { label: 'YTD', key: 'ytd' },
                { label: '1Y', key: '1y' },
              ].map(({ label, key }) => (
                <div key={key} className="bg-background-secondary rounded-lg p-2 text-center">
                  <div className="text-xs text-text-muted">{label}</div>
                  <div className={clsx('text-sm font-mono font-semibold mt-0.5', getReturnColor(returns[key]))}>
                    {formatReturn(returns[key])}
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Quick Stats */}
          <div className="flex-shrink-0 space-y-1">
            <div className="flex gap-4 text-xs">
              <div>
                <div className="text-text-muted">52W High</div>
                <div className="font-mono text-text-primary">${(quote?.week_52_high || 0).toFixed(2)}</div>
              </div>
              <div>
                <div className="text-text-muted">52W Low</div>
                <div className="font-mono text-text-primary">${(quote?.week_52_low || 0).toFixed(2)}</div>
              </div>
              <div>
                <div className="text-text-muted">Market Cap</div>
                <div className="font-mono text-text-primary">
                  ${((quote?.market_cap || 0) / 1e9).toFixed(2)}B
                </div>
              </div>
            </div>
            {tech.trend_regime && (
              <div className="flex items-center gap-1.5 mt-2">
                {getTrendIcon(tech.trend_regime)}
                <span className="text-xs text-text-secondary capitalize">
                  {tech.trend_regime?.replace(/_/g, ' ')}
                </span>
                {tech.rsi && (
                  <span className="text-xs text-text-muted ml-2">RSI: {tech.rsi?.toFixed(1)}</span>
                )}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* ─── Recommendation Banner ───────────────────────────────────────────── */}
      {decision && (
        <div className="card">
          <div className="flex flex-wrap items-start gap-4">
            <RecommendationBadge
              action={decision.action}
              conviction={decision.conviction}
              confidence={decision.confidence}
              size="lg"
            />
            <div className="flex-1 min-w-0">
              <div className="text-xs text-text-muted uppercase tracking-wider mb-1">Decision Rationale</div>
              <div className="space-y-1">
                {(decision.rationale || []).slice(0, 3).map((r: string, i: number) => (
                  <div key={i} className="flex items-start gap-2 text-sm text-text-secondary">
                    <span className="text-accent-blue mt-0.5 flex-shrink-0">›</span>
                    <span>{r}</span>
                  </div>
                ))}
              </div>
            </div>
            {composite?.score && (
              <div className="flex-shrink-0 text-center">
                <div className={clsx(
                  'text-4xl font-bold font-mono',
                  composite.score >= 65 ? 'text-accent-green' :
                  composite.score >= 50 ? 'text-accent-yellow' : 'text-accent-red'
                )}>
                  {composite.score?.toFixed(0)}
                </div>
                <div className="text-xs text-text-muted">Composite Score</div>
                <div className="text-sm text-text-secondary">{composite.grade}</div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* ─── Special Conditions ─────────────────────────────────────────────── */}
      {conditions?.conditions && conditions.conditions.length > 0 && (
        <div className="space-y-2">
          {conditions.conditions.slice(0, 3).map((cond: any, i: number) => (
            <div key={i} className={clsx(
              'card border flex items-start gap-3',
              cond.severity === 'high' ? 'border-accent-red/30 bg-accent-red/5' :
              cond.severity === 'medium' ? 'border-accent-yellow/30 bg-accent-yellow/5' :
              'border-accent-green/30 bg-accent-green/5'
            )}>
              <AlertTriangle size={14} className={clsx(
                'flex-shrink-0 mt-0.5',
                cond.severity === 'high' ? 'text-accent-red' :
                cond.severity === 'medium' ? 'text-accent-yellow' : 'text-accent-green'
              )} />
              <div>
                <div className="text-sm font-medium text-text-primary">{cond.message}</div>
                <div className="text-xs text-text-muted mt-0.5">{cond.action_implication}</div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* ─── 8 Intelligence Scores ──────────────────────────────────────────── */}
      <div>
        <div className="text-xs text-text-muted uppercase tracking-wider mb-3">Intelligence Scores</div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
          {Object.entries(SCORE_LABELS).map(([key, label]) => {
            const score = allScores[key]
            const details = scores?.details?.[key]
            return (
              <div key={key} className="card">
                <ScoreGauge
                  score={score || 50}
                  label={label}
                  showGrade={true}
                  detail={details?.interpretation?.slice(0, 80) + '...'}
                />
              </div>
            )
          })}

          {/* Composite Card */}
          <div className="card sm:col-span-2 lg:col-span-1 border-accent-blue/20 bg-gradient-to-br from-accent-blue/5 to-transparent">
            <ScoreGauge
              score={composite?.score || 50}
              label="Composite Score"
              size="lg"
              showGrade={true}
            />
            <div className="mt-2 text-xs text-text-muted">
              {composite?.interpretation?.slice(0, 100)}...
            </div>
          </div>
        </div>
      </div>

      {/* ─── Key Levels Grid ────────────────────────────────────────────────── */}
      {decision?.price_levels && (
        <div>
          <div className="text-xs text-text-muted uppercase tracking-wider mb-3">Key Price Levels</div>
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2">
            <div className="card text-center">
              <div className="text-xs text-text-muted mb-1">Immediate Entry</div>
              <div className="font-mono font-bold text-accent-blue">
                ${decision.price_levels.entry?.immediate?.toFixed(2)}
              </div>
            </div>
            <div className="card text-center">
              <div className="text-xs text-text-muted mb-1">Pullback Entry</div>
              <div className="font-mono font-bold text-cyan-400">
                ${decision.price_levels.entry?.pullback_entry?.toFixed(2)}
              </div>
            </div>
            <div className="card text-center">
              <div className="text-xs text-text-muted mb-1">Near Target</div>
              <div className="font-mono font-bold text-accent-green">
                ${decision.price_levels.targets?.near_term?.toFixed(2)}
              </div>
            </div>
            <div className="card text-center">
              <div className="text-xs text-text-muted mb-1">Mid Target</div>
              <div className="font-mono font-bold text-accent-green">
                ${decision.price_levels.targets?.mid_term?.toFixed(2)}
              </div>
            </div>
            <div className="card text-center">
              <div className="text-xs text-text-muted mb-1">Stop Loss</div>
              <div className="font-mono font-bold text-accent-red">
                ${decision.price_levels.risk_management?.stop_standard?.toFixed(2)}
              </div>
            </div>
            <div className="card text-center">
              <div className="text-xs text-text-muted mb-1">Risk/Reward</div>
              <div className={clsx(
                'font-mono font-bold',
                (decision.price_levels.risk_reward?.to_near_target || 0) >= 2 ? 'text-accent-green' : 'text-accent-yellow'
              )}>
                {decision.price_levels.risk_reward?.to_near_target?.toFixed(1)}:1
              </div>
            </div>
          </div>
        </div>
      )}

      {/* ─── Signal Summary ─────────────────────────────────────────────────── */}
      {decision?.signals && (
        <div>
          <div className="text-xs text-text-muted uppercase tracking-wider mb-3">Signal Summary</div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
            {Object.entries(decision.signals).map(([key, sig]: [string, any]) => (
              <div key={key} className={clsx(
                'card flex items-center gap-2',
                sig.signal === 'bullish' ? 'border-accent-green/20' :
                sig.signal === 'bearish' ? 'border-accent-red/20' : 'border-border-default'
              )}>
                <div className={clsx(
                  'signal-dot',
                  sig.signal === 'bullish' ? 'signal-bullish' :
                  sig.signal === 'bearish' ? 'signal-bearish' : 'signal-neutral'
                )} />
                <div>
                  <div className="text-xs font-medium capitalize">{key}</div>
                  <div className={clsx(
                    'text-xs capitalize',
                    sig.signal === 'bullish' ? 'text-accent-green' :
                    sig.signal === 'bearish' ? 'text-accent-red' : 'text-text-muted'
                  )}>
                    {sig.signal}
                  </div>
                </div>
                <div className="ml-auto text-xs font-mono text-text-muted">
                  {sig.score?.toFixed(0)}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

export default ExecutiveDashboard
