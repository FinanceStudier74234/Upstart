/**
 * UPST Intelligence Platform - Price Action Command Center
 * Shows charts, technical indicators, support/resistance, buy/sell zones.
 */
import React, { useState } from 'react'
import { clsx } from 'clsx'
import { ComposedChart, Line, Bar, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, ReferenceLine } from 'recharts'
import { useOHLCV, useTechnical } from '../../hooks/useUpstData'

const TIMEFRAMES = [
  { label: '1D', period: '5d', interval: '5m' },
  { label: '5D', period: '5d', interval: '15m' },
  { label: '1M', period: '1mo', interval: '1h' },
  { label: '3M', period: '3mo', interval: '1d' },
  { label: '6M', period: '6mo', interval: '1d' },
  { label: '1Y', period: '1y', interval: '1d' },
  { label: '2Y', period: '2y', interval: '1wk' },
]

const TREND_COLORS: Record<string, string> = {
  strong_uptrend: 'text-accent-green',
  uptrend: 'text-accent-green',
  sideways_bullish: 'text-cyan-400',
  sideways: 'text-accent-yellow',
  sideways_bearish: 'text-orange-400',
  downtrend: 'text-accent-red',
  strong_downtrend: 'text-accent-red',
  unknown: 'text-text-muted',
}

interface PriceChartProps {
  data: any[]
  spot?: number
  supports?: number[]
  resistances?: number[]
}

const PriceChart: React.FC<PriceChartProps> = ({ data, spot, supports = [], resistances = [] }) => {
  const [showMA, setShowMA] = useState(true)
  const [showBB, setShowBB] = useState(false)
  const [showVolume, setShowVolume] = useState(true)

  if (!data?.length) return (
    <div className="h-80 flex items-center justify-center text-text-muted text-sm">
      Loading chart data...
    </div>
  )

  const dateKey = data[0]?.date ? 'date' : 'datetime'
  const recentData = data.slice(-120) // Show last 120 bars

  return (
    <div>
      <div className="flex gap-2 mb-3">
        {[['MA', showMA, setShowMA], ['BB', showBB, setShowBB], ['Vol', showVolume, setShowVolume]].map(([label, active, setActive]) => (
          <button
            key={label as string}
            onClick={() => (setActive as any)(!active)}
            className={clsx(
              'px-2 py-1 text-xs rounded border transition-all',
              active ? 'border-accent-blue/50 text-accent-blue bg-accent-blue/10' : 'border-border-default text-text-muted'
            )}
          >
            {label as string}
          </button>
        ))}
      </div>

      <ResponsiveContainer width="100%" height={320}>
        <ComposedChart data={recentData} margin={{ top: 5, right: 5, bottom: 5, left: 5 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#1e2d4d" />
          <XAxis
            dataKey={dateKey}
            tick={{ fill: '#4a5578', fontSize: 10 }}
            tickFormatter={(v) => v ? String(v).slice(5, 10) : ''}
          />
          <YAxis
            domain={['auto', 'auto']}
            tick={{ fill: '#4a5578', fontSize: 10 }}
            tickFormatter={(v) => `$${v.toFixed(0)}`}
            width={55}
          />
          <Tooltip
            contentStyle={{ background: '#0f1526', border: '1px solid #1e2d4d', borderRadius: '8px' }}
            labelStyle={{ color: '#8b9cc8' }}
            itemStyle={{ color: '#f0f4ff' }}
            formatter={(value: any, name: string) => [`$${Number(value).toFixed(2)}`, name]}
          />

          {/* Price candle (using line for simplicity) */}
          <Line type="monotone" dataKey="close" stroke="#f0f4ff" dot={false} strokeWidth={1.5} name="UPST" />

          {/* Moving averages */}
          {showMA && <Line type="monotone" dataKey="sma20" stroke="#06b6d4" dot={false} strokeWidth={1} strokeDasharray="0" name="SMA20" />}
          {showMA && <Line type="monotone" dataKey="sma50" stroke="#f59e0b" dot={false} strokeWidth={1} name="SMA50" />}
          {showMA && <Line type="monotone" dataKey="sma200" stroke="#8b5cf6" dot={false} strokeWidth={1} name="SMA200" />}

          {/* Bollinger Bands */}
          {showBB && <Line type="monotone" dataKey="bb_upper" stroke="#2563eb" dot={false} strokeWidth={1} strokeDasharray="3 3" name="BB Upper" />}
          {showBB && <Line type="monotone" dataKey="bb_lower" stroke="#2563eb" dot={false} strokeWidth={1} strokeDasharray="3 3" name="BB Lower" />}

          {/* Support/resistance lines */}
          {supports.slice(0, 3).map((s) => (
            <ReferenceLine key={`s-${s}`} y={s} stroke="#10b981" strokeDasharray="4 4" strokeWidth={1} />
          ))}
          {resistances.slice(0, 3).map((r) => (
            <ReferenceLine key={`r-${r}`} y={r} stroke="#ef4444" strokeDasharray="4 4" strokeWidth={1} />
          ))}
        </ComposedChart>
      </ResponsiveContainer>

      {/* Volume */}
      {showVolume && (
        <ResponsiveContainer width="100%" height={60}>
          <ComposedChart data={recentData} margin={{ top: 0, right: 5, bottom: 0, left: 5 }}>
            <XAxis dataKey={dateKey} hide />
            <YAxis hide />
            <Bar dataKey="volume" fill="#2563eb" opacity={0.4} name="Volume" />
          </ComposedChart>
        </ResponsiveContainer>
      )}
    </div>
  )
}

export const PriceActionCenter: React.FC = () => {
  const [selectedTF, setSelectedTF] = useState(4) // Default 6M
  const tf = TIMEFRAMES[selectedTF]

  const { data: ohlcv } = useOHLCV(tf.period, tf.interval)
  const { data: tech } = useTechnical('1d')

  const chartData = ohlcv?.data || []
  const supports = tech?.support_levels || []
  const resistances = tech?.resistance_levels || []

  return (
    <div className="space-y-4 animate-fade-in">
      <div className="flex items-center justify-between">
        <h2 className="text-sm font-semibold text-text-secondary uppercase tracking-wider">
          Price Action Command Center
        </h2>
        <div className="flex gap-1">
          {TIMEFRAMES.map((t, i) => (
            <button
              key={t.label}
              onClick={() => setSelectedTF(i)}
              className={clsx(
                'px-3 py-1 text-xs rounded transition-all',
                selectedTF === i
                  ? 'bg-accent-blue text-white'
                  : 'text-text-muted hover:text-text-primary hover:bg-background-hover'
              )}
            >
              {t.label}
            </button>
          ))}
        </div>
      </div>

      {/* Main Chart */}
      <div className="card">
        <div className="flex items-center justify-between mb-3">
          <div className="text-xs text-text-muted">UPST / USD · {tf.label}</div>
          <div className="flex items-center gap-3 text-xs">
            <span className="flex items-center gap-1"><span className="w-3 h-0.5 bg-cyan-400 inline-block" /> SMA20</span>
            <span className="flex items-center gap-1"><span className="w-3 h-0.5 bg-accent-yellow inline-block" /> SMA50</span>
            <span className="flex items-center gap-1"><span className="w-3 h-0.5 bg-accent-purple inline-block" /> SMA200</span>
            <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-accent-green inline-block" /> Support</span>
            <span className="flex items-center gap-1"><span className="w-2 h-2 rounded-full bg-accent-red inline-block" /> Resistance</span>
          </div>
        </div>
        <PriceChart data={chartData} supports={supports} resistances={resistances} />
      </div>

      {/* Technical Indicators Grid */}
      {tech && (
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-5 gap-3">
          {[
            { label: 'RSI (14)', value: tech.rsi_14?.toFixed(1), signal: tech.rsi_signal },
            { label: 'MACD', value: tech.macd?.toFixed(3), signal: tech.macd_bullish ? 'bullish' : 'bearish' },
            { label: 'SMA 20', value: `$${tech.sma_20?.toFixed(2)}`, signal: (tech.current_price || 0) > (tech.sma_20 || 0) ? 'bullish' : 'bearish' },
            { label: 'SMA 50', value: `$${tech.sma_50?.toFixed(2)}`, signal: (tech.current_price || 0) > (tech.sma_50 || 0) ? 'bullish' : 'bearish' },
            { label: 'SMA 200', value: `$${tech.sma_200?.toFixed(2)}`, signal: (tech.current_price || 0) > (tech.sma_200 || 0) ? 'bullish' : 'bearish' },
            { label: 'BB %B', value: tech.bb_pct_b?.toFixed(3), signal: (tech.bb_pct_b || 0) > 0.8 ? 'overbought' : (tech.bb_pct_b || 0) < 0.2 ? 'oversold' : 'neutral' },
            { label: 'ATR (14)', value: `$${tech.atr_14?.toFixed(2)}`, signal: 'neutral' },
            { label: 'Vol Ratio', value: tech.volume_ratio?.toFixed(2) + 'x', signal: (tech.volume_ratio || 1) > 1.5 ? 'bullish' : 'neutral' },
            { label: 'Stoch K', value: tech.stoch_k?.toFixed(1), signal: (tech.stoch_k || 50) > 80 ? 'overbought' : (tech.stoch_k || 50) < 20 ? 'oversold' : 'neutral' },
            { label: 'Trend', value: tech.trend_regime?.replace(/_/g, ' '), signal: tech.trend_regime?.includes('uptrend') ? 'bullish' : tech.trend_regime?.includes('downtrend') ? 'bearish' : 'neutral' },
          ].map(({ label, value, signal }) => (
            <div key={label} className="card text-center">
              <div className="text-xs text-text-muted mb-1">{label}</div>
              <div className="font-mono text-sm font-semibold text-text-primary">{value || '—'}</div>
              <div className={clsx(
                'text-xs mt-1 capitalize',
                signal === 'bullish' ? 'text-accent-green' :
                signal === 'bearish' || signal === 'overbought' ? 'text-accent-red' :
                signal === 'oversold' ? 'text-cyan-400' : 'text-text-muted'
              )}>
                {signal}
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Support/Resistance Table */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <div className="card">
          <div className="text-xs text-text-muted uppercase tracking-wider mb-3 flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-accent-green" /> Support Levels
          </div>
          <div className="space-y-2">
            {(tech?.support_levels || []).slice(0, 5).map((level: number, i: number) => (
              <div key={i} className="flex items-center justify-between">
                <span className="text-xs text-text-muted">S{i + 1}</span>
                <span className="font-mono text-sm text-accent-green">${level.toFixed(2)}</span>
                <span className="text-xs text-text-muted">
                  {tech?.current_price ? `${((level - tech.current_price) / tech.current_price * 100).toFixed(1)}%` : ''}
                </span>
              </div>
            ))}
          </div>
        </div>
        <div className="card">
          <div className="text-xs text-text-muted uppercase tracking-wider mb-3 flex items-center gap-2">
            <span className="w-2 h-2 rounded-full bg-accent-red" /> Resistance Levels
          </div>
          <div className="space-y-2">
            {(tech?.resistance_levels || []).slice(0, 5).map((level: number, i: number) => (
              <div key={i} className="flex items-center justify-between">
                <span className="text-xs text-text-muted">R{i + 1}</span>
                <span className="font-mono text-sm text-accent-red">${level.toFixed(2)}</span>
                <span className="text-xs text-text-muted">
                  {tech?.current_price ? `+${((level - tech.current_price) / tech.current_price * 100).toFixed(1)}%` : ''}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* Buy/Trim Zones */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        <div className="card border-accent-green/20">
          <div className="text-xs text-accent-green uppercase tracking-wider mb-3">Buy / Accumulation Zones</div>
          <div className="space-y-2">
            {(tech?.buy_zones || []).slice(0, 4).map((zone: any, i: number) => (
              <div key={i} className={clsx(
                'flex items-center justify-between px-3 py-2 rounded-lg',
                zone.quality === 'strong' ? 'bg-accent-green/10' : 'bg-background-secondary'
              )}>
                <span className="text-xs text-text-muted">{zone.type?.replace(/_/g, ' ')}</span>
                <span className="font-mono text-sm text-accent-green font-semibold">${zone.level?.toFixed(2)}</span>
                <span className={clsx('text-xs badge', zone.quality === 'strong' ? 'badge-bullish' : 'badge-neutral')}>
                  {zone.quality}
                </span>
              </div>
            ))}
          </div>
        </div>
        <div className="card border-accent-red/20">
          <div className="text-xs text-accent-red uppercase tracking-wider mb-3">Trim / Exit Zones</div>
          <div className="space-y-2">
            {(tech?.trim_zones || []).slice(0, 4).map((zone: any, i: number) => (
              <div key={i} className={clsx(
                'flex items-center justify-between px-3 py-2 rounded-lg',
                zone.quality === 'strong' ? 'bg-accent-red/10' : 'bg-background-secondary'
              )}>
                <span className="text-xs text-text-muted">{zone.type?.replace(/_/g, ' ')}</span>
                <span className="font-mono text-sm text-accent-red font-semibold">${zone.level?.toFixed(2)}</span>
                <span className={clsx('text-xs badge', zone.quality === 'strong' ? 'badge-bearish' : 'badge-neutral')}>
                  {zone.quality}
                </span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}

export default PriceActionCenter
