import React from 'react'
import { clsx } from 'clsx'

interface ScoreGaugeProps {
  score: number
  label: string
  size?: 'sm' | 'md' | 'lg'
  showGrade?: boolean
  detail?: string
}

const getColor = (score: number) => {
  if (score >= 75) return { bar: 'bg-accent-green', text: 'text-accent-green', glow: 'shadow-accent-green/20' }
  if (score >= 60) return { bar: 'bg-cyan-400', text: 'text-cyan-400', glow: 'shadow-cyan-400/20' }
  if (score >= 45) return { bar: 'bg-accent-yellow', text: 'text-accent-yellow', glow: 'shadow-accent-yellow/20' }
  if (score >= 30) return { bar: 'bg-orange-400', text: 'text-orange-400', glow: 'shadow-orange-400/20' }
  return { bar: 'bg-accent-red', text: 'text-accent-red', glow: 'shadow-accent-red/20' }
}

const getGrade = (score: number): string => {
  if (score >= 90) return 'A+'
  if (score >= 80) return 'A'
  if (score >= 70) return 'B+'
  if (score >= 60) return 'B'
  if (score >= 50) return 'C+'
  if (score >= 40) return 'C'
  if (score >= 30) return 'D'
  return 'F'
}

export const ScoreGauge: React.FC<ScoreGaugeProps> = ({
  score, label, size = 'md', showGrade = true, detail
}) => {
  const colors = getColor(score)
  const grade = getGrade(score)
  const pct = Math.max(0, Math.min(100, score))

  const sizeClasses = {
    sm: { value: 'text-lg', label: 'text-xs', bar: 'h-1' },
    md: { value: 'text-2xl', label: 'text-xs', bar: 'h-1.5' },
    lg: { value: 'text-3xl', label: 'text-sm', bar: 'h-2' },
  }

  const sc = sizeClasses[size]

  return (
    <div className="flex flex-col gap-2">
      <div className="flex items-baseline justify-between">
        <span className="text-xs text-text-muted uppercase tracking-wider">{label}</span>
        {showGrade && (
          <span className={clsx('text-xs font-bold font-mono', colors.text)}>{grade}</span>
        )}
      </div>
      <div className="flex items-center gap-3">
        <span className={clsx('font-bold font-mono', sc.value, colors.text)}>
          {score.toFixed(0)}
        </span>
        <div className="flex-1">
          <div className={clsx('score-bar', sc.bar)}>
            <div
              className={clsx('score-bar-fill', colors.bar)}
              style={{ width: `${pct}%` }}
            />
          </div>
        </div>
        <span className="text-xs text-text-muted">/100</span>
      </div>
      {detail && <span className="text-xs text-text-muted">{detail}</span>}
    </div>
  )
}

export default ScoreGauge
