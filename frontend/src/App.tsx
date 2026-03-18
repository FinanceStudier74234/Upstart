/**
 * UPST Intelligence Platform - Main App
 * Tabbed navigation across all intelligence modules.
 */
import React, { useState, useEffect } from 'react'
import { clsx } from 'clsx'
import {
  LayoutDashboard, TrendingUp, Zap, DollarSign, BarChart3,
  Globe, Calculator, Brain, Newspaper, Activity, Target, TrendingDown
} from 'lucide-react'
import ExecutiveDashboard from './components/ExecutiveDashboard/ExecutiveDashboard'
import PriceActionCenter from './components/PriceAction/PriceActionCenter'
import OptionsCenter from './components/OptionsCenter/OptionsCenter'
import FundingCenter from './components/FundingCenter/FundingCenter'
import TradeDecisionCenter from './components/TradeDecision/TradeDecisionCenter'
import ValuationEngine from './components/ValuationEngine/ValuationEngine'
import MacroCenter from './components/MacroCenter/MacroCenter'
import OriginationEngine from './components/OriginationEngine/OriginationEngine'
import ProbabilityEngine from './components/ProbabilityEngine/ProbabilityEngine'
import { useQuote, useAllScores } from './hooks/useUpstData'

const MODULES = [
  { id: 'dashboard', label: 'Dashboard', icon: LayoutDashboard, component: ExecutiveDashboard },
  { id: 'price', label: 'Price Action', icon: TrendingUp, component: PriceActionCenter },
  { id: 'options', label: 'Options', icon: Zap, component: OptionsCenter },
  { id: 'funding', label: 'Funding', icon: DollarSign, component: FundingCenter },
  { id: 'decision', label: 'Trade Decision', icon: Brain, component: TradeDecisionCenter },
  { id: 'valuation', label: 'Valuation', icon: Calculator, component: ValuationEngine },
  { id: 'macro', label: 'Macro', icon: Globe, component: MacroCenter },
  { id: 'origination', label: 'Origination', icon: BarChart3, component: OriginationEngine },
  { id: 'probability', label: 'Probability', icon: Target, component: ProbabilityEngine },
]

const getPriceColor = (change: number) =>
  change > 0 ? 'text-accent-green' : change < 0 ? 'text-accent-red' : 'text-text-muted'

const getRecColor = (action: string) => {
  if (action?.includes('buy') || action === 'strong_buy') return 'text-accent-green'
  if (action?.includes('sell') || action === 'avoid') return 'text-accent-red'
  return 'text-accent-yellow'
}

export const App: React.FC = () => {
  const [activeModule, setActiveModule] = useState('dashboard')
  const [currentTime, setCurrentTime] = useState(new Date())

  const { data: quote } = useQuote()
  const { data: scores } = useAllScores()

  const composite = scores?.composite
  const recommendation = composite?.recommendation

  // Live clock
  useEffect(() => {
    const timer = setInterval(() => setCurrentTime(new Date()), 1000)
    return () => clearInterval(timer)
  }, [])

  const ActiveComponent = MODULES.find(m => m.id === activeModule)?.component || ExecutiveDashboard

  return (
    <div className="min-h-screen bg-background-primary flex flex-col">
      {/* ─── Top Navigation Bar ───────────────────────────────────────────────── */}
      <header className="bg-background-secondary border-b border-border-default sticky top-0 z-50">
        <div className="flex items-center px-4 py-2 gap-4">
          {/* Brand */}
          <div className="flex items-center gap-2 flex-shrink-0">
            <Activity className="text-accent-blue" size={20} />
            <div>
              <div className="text-sm font-bold text-text-primary tracking-wider">UPST INTEL</div>
              <div className="text-xs text-text-muted">Intelligence Platform</div>
            </div>
          </div>

          <div className="w-px h-8 bg-border-default" />

          {/* Live Price Ticker */}
          {quote && (
            <div className="flex items-center gap-4 flex-shrink-0">
              <div>
                <div className="text-xs text-text-muted">UPST</div>
                <div className="font-mono font-bold text-text-primary">${quote.price?.toFixed(2)}</div>
              </div>
              <div className={clsx('font-mono text-sm font-semibold', getPriceColor(quote.day_change || 0))}>
                {(quote.day_change || 0) >= 0 ? '+' : ''}{quote.day_change?.toFixed(2)}
                <span className="ml-1">({(quote.day_change_pct || 0) >= 0 ? '+' : ''}{quote.day_change_pct?.toFixed(2)}%)</span>
              </div>
              <div className="text-xs text-text-muted">
                Vol: {((quote.volume || 0) / 1e6).toFixed(1)}M
              </div>
            </div>
          )}

          <div className="w-px h-8 bg-border-default" />

          {/* Composite Score + Rec */}
          {composite && (
            <div className="flex items-center gap-2 flex-shrink-0">
              <div className={clsx(
                'px-3 py-1 rounded-lg text-xs font-bold font-mono',
                composite.score >= 65 ? 'bg-accent-green/20 text-accent-green' :
                composite.score >= 50 ? 'bg-accent-yellow/20 text-accent-yellow' :
                'bg-accent-red/20 text-accent-red'
              )}>
                {composite.score?.toFixed(0)} / 100
              </div>
              <div className={clsx('text-xs font-bold uppercase', getRecColor(recommendation || ''))}>
                {recommendation?.replace(/_/g, ' ')}
              </div>
            </div>
          )}

          {/* Spacer */}
          <div className="flex-1" />

          {/* Time */}
          <div className="text-xs font-mono text-text-muted flex-shrink-0">
            <div>{currentTime.toUTCString().slice(17, 25)} UTC</div>
          </div>

          {/* Live indicator */}
          <div className="flex items-center gap-1.5 flex-shrink-0">
            <div className="w-1.5 h-1.5 rounded-full bg-accent-green animate-pulse" />
            <span className="text-xs text-text-muted">LIVE</span>
          </div>
        </div>

        {/* Module Navigation */}
        <div className="flex gap-0 px-4 overflow-x-auto">
          {MODULES.map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              onClick={() => setActiveModule(id)}
              className={clsx(
                'flex items-center gap-1.5 px-4 py-2.5 text-xs font-medium border-b-2 transition-all whitespace-nowrap',
                activeModule === id
                  ? 'border-accent-blue text-accent-blue'
                  : 'border-transparent text-text-muted hover:text-text-primary hover:border-border-hover'
              )}
            >
              <Icon size={13} />
              {label}
            </button>
          ))}
        </div>
      </header>

      {/* ─── Main Content ─────────────────────────────────────────────────────── */}
      <main className="flex-1 p-4 overflow-auto">
        <div className="max-w-screen-2xl mx-auto">
          <ActiveComponent />
        </div>
      </main>

      {/* ─── Status Bar ──────────────────────────────────────────────────────── */}
      <footer className="bg-background-secondary border-t border-border-default px-4 py-1.5 flex items-center justify-between text-xs text-text-muted">
        <div className="flex items-center gap-4">
          <span>UPST Intelligence Platform v1.0</span>
          <span>·</span>
          <span>Data: yfinance · FRED · SEC EDGAR</span>
          <span>·</span>
          <span>For research and education only. Not financial advice.</span>
        </div>
        <div className="flex items-center gap-3">
          <span>Price refresh: 30s</span>
          <span>·</span>
          <span>Options refresh: 60s</span>
          <span>·</span>
          <span>Scores refresh: 60s</span>
        </div>
      </footer>
    </div>
  )
}

export default App
