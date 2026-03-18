import React from 'react'
import { clsx } from 'clsx'
import { TrendingUp, TrendingDown, Minus, AlertTriangle, ArrowUpCircle, ArrowDownCircle } from 'lucide-react'

const RECOMMENDATION_CONFIG: Record<string, { label: string; color: string; bg: string; border: string; icon: React.ReactNode }> = {
  strong_buy: {
    label: 'STRONG BUY',
    color: 'text-accent-green',
    bg: 'bg-accent-green/10',
    border: 'border-accent-green/40',
    icon: <ArrowUpCircle size={20} className="text-accent-green" />,
  },
  buy: {
    label: 'BUY',
    color: 'text-accent-green',
    bg: 'bg-accent-green/10',
    border: 'border-accent-green/30',
    icon: <TrendingUp size={20} className="text-accent-green" />,
  },
  buy_on_pullback: {
    label: 'BUY ON PULLBACK',
    color: 'text-cyan-400',
    bg: 'bg-cyan-400/10',
    border: 'border-cyan-400/30',
    icon: <TrendingUp size={20} className="text-cyan-400" />,
  },
  hold: {
    label: 'HOLD',
    color: 'text-accent-yellow',
    bg: 'bg-accent-yellow/10',
    border: 'border-accent-yellow/30',
    icon: <Minus size={20} className="text-accent-yellow" />,
  },
  hold_reduce_risk: {
    label: 'HOLD / REDUCE',
    color: 'text-orange-400',
    bg: 'bg-orange-400/10',
    border: 'border-orange-400/30',
    icon: <AlertTriangle size={20} className="text-orange-400" />,
  },
  reduce: {
    label: 'REDUCE',
    color: 'text-orange-400',
    bg: 'bg-orange-400/10',
    border: 'border-orange-400/30',
    icon: <TrendingDown size={20} className="text-orange-400" />,
  },
  sell: {
    label: 'SELL',
    color: 'text-accent-red',
    bg: 'bg-accent-red/10',
    border: 'border-accent-red/40',
    icon: <ArrowDownCircle size={20} className="text-accent-red" />,
  },
  avoid: {
    label: 'AVOID',
    color: 'text-accent-red',
    bg: 'bg-accent-red/10',
    border: 'border-accent-red/30',
    icon: <AlertTriangle size={20} className="text-accent-red" />,
  },
}

interface RecommendationBadgeProps {
  action: string
  conviction?: string
  confidence?: string
  size?: 'sm' | 'md' | 'lg'
}

export const RecommendationBadge: React.FC<RecommendationBadgeProps> = ({
  action, conviction, confidence, size = 'md'
}) => {
  const config = RECOMMENDATION_CONFIG[action] || RECOMMENDATION_CONFIG['hold']

  const sizeClasses = {
    sm: 'px-3 py-1.5 text-sm',
    md: 'px-5 py-3 text-base',
    lg: 'px-7 py-4 text-lg',
  }

  return (
    <div className={clsx(
      'flex items-center gap-3 rounded-xl border font-bold tracking-wide',
      config.bg, config.border, config.color, sizeClasses[size]
    )}>
      {config.icon}
      <div>
        <div>{config.label}</div>
        {(conviction || confidence) && (
          <div className="text-xs font-normal text-text-muted mt-0.5">
            {conviction && `${conviction.toUpperCase()} conviction`}
            {conviction && confidence && ' · '}
            {confidence && `${confidence.toUpperCase()} confidence`}
          </div>
        )}
      </div>
    </div>
  )
}

export default RecommendationBadge
