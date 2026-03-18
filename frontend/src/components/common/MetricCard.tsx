import React from 'react'
import { clsx } from 'clsx'
import { TrendingUp, TrendingDown, Minus } from 'lucide-react'

interface MetricCardProps {
  label: string
  value: string | number | null
  subValue?: string
  change?: number
  format?: 'price' | 'percent' | 'number' | 'millions' | 'raw'
  size?: 'sm' | 'md' | 'lg'
  suffix?: string
  prefix?: string
  children?: React.ReactNode
  className?: string
  loading?: boolean
}

const formatValue = (value: string | number | null, format: string): string => {
  if (value === null || value === undefined) return '—'
  if (typeof value === 'string') return value

  switch (format) {
    case 'price': return `$${value.toFixed(2)}`
    case 'percent': return `${value >= 0 ? '+' : ''}${value.toFixed(2)}%`
    case 'millions':
      if (Math.abs(value) >= 1000) return `$${(value / 1000).toFixed(2)}B`
      return `$${value.toFixed(0)}M`
    case 'number': return value.toLocaleString()
    default: return String(value)
  }
}

export const MetricCard: React.FC<MetricCardProps> = ({
  label, value, subValue, change, format = 'raw', size = 'md',
  suffix, prefix, children, className, loading
}) => {
  const isPositive = change !== undefined ? change > 0 : undefined
  const isNegative = change !== undefined ? change < 0 : undefined

  const sizeClasses = {
    sm: { value: 'text-xl', label: 'text-xs' },
    md: { value: 'text-2xl', label: 'text-xs' },
    lg: { value: 'text-3xl', label: 'text-sm' },
  }

  const sc = sizeClasses[size]

  if (loading) {
    return (
      <div className={clsx('card', className)}>
        <div className="loading-shimmer h-3 w-20 mb-2" />
        <div className="loading-shimmer h-8 w-32 mb-1" />
        <div className="loading-shimmer h-3 w-16" />
      </div>
    )
  }

  return (
    <div className={clsx('card', className)}>
      <div className="metric-label mb-1">{label}</div>
      <div className={clsx('font-mono font-bold text-text-primary', sc.value)}>
        {prefix}{formatValue(value, format)}{suffix}
      </div>
      {(subValue || change !== undefined) && (
        <div className="flex items-center gap-1 mt-1">
          {change !== undefined && (
            <span className={clsx(
              'flex items-center gap-0.5 text-xs font-medium font-mono',
              isPositive ? 'text-accent-green' : isNegative ? 'text-accent-red' : 'text-text-muted'
            )}>
              {isPositive ? <TrendingUp size={11} /> : isNegative ? <TrendingDown size={11} /> : <Minus size={11} />}
              {change > 0 ? '+' : ''}{change.toFixed(2)}%
            </span>
          )}
          {subValue && <span className="text-xs text-text-muted">{subValue}</span>}
        </div>
      )}
      {children}
    </div>
  )
}

export default MetricCard
