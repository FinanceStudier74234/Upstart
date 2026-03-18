/**
 * UPST Intelligence Platform - Funding Command Center
 */
import React from 'react'
import { clsx } from 'clsx'
import { PieChart, Pie, Cell, ResponsiveContainer, Tooltip, BarChart, Bar, XAxis, YAxis, CartesianGrid } from 'recharts'
import { useFundingSnapshot, useFundingTimeline } from '../../hooks/useUpstData'
import ScoreGauge from '../common/ScoreGauge'

const STATUS_COLORS: Record<string, string> = {
  active: 'text-accent-green',
  announced: 'text-cyan-400',
  expiring_soon: 'text-accent-yellow',
  expired: 'text-text-muted',
}

const TYPE_COLORS = ['#10b981', '#06b6d4', '#8b5cf6', '#f59e0b', '#2563eb']

export const FundingCenter: React.FC = () => {
  const { data: fundingData } = useFundingSnapshot()
  const { data: timelineData } = useFundingTimeline()

  const snapshot = fundingData?.snapshot
  const stress = fundingData?.stress
  const agreements = snapshot?.active_agreements || []
  const warnings = snapshot?.warnings || []

  // Type breakdown for pie chart
  const typeData = [
    { name: 'Forward Flow', value: snapshot?.forward_flow_m || 0 },
    { name: 'Warehouse', value: snapshot?.warehouse_m || 0 },
    { name: 'Securitization', value: snapshot?.abs_m || 0 },
  ].filter(d => d.value > 0)

  // Coverage bar chart
  const coverageData = Object.entries(fundingData?.coverage_scenarios?.coverage_scenarios || {}).map(([k, v]: [string, any]) => ({
    scenario: k,
    months: v.months_funded,
    label: v.growth_assumption,
  }))

  return (
    <div className="space-y-4 animate-fade-in">
      <h2 className="text-sm font-semibold text-text-secondary uppercase tracking-wider">
        Funding Command Center
      </h2>

      {/* Warnings */}
      {warnings.length > 0 && (
        <div className="space-y-2">
          {warnings.map((w: any, i: number) => (
            <div key={i} className={clsx(
              'card border flex items-start gap-3',
              w.level === 'critical' ? 'border-accent-red/40 bg-accent-red/5' : 'border-accent-yellow/30 bg-accent-yellow/5'
            )}>
              <div className={clsx('font-bold text-sm', w.level === 'critical' ? 'text-accent-red' : 'text-accent-yellow')}>
                {w.level.toUpperCase()}
              </div>
              <div className="text-sm text-text-secondary">{w.message}</div>
            </div>
          ))}
        </div>
      )}

      {/* Key Metrics */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3">
        {[
          { label: 'Total Committed', value: `$${(snapshot?.total_committed_funding_m || 0).toFixed(0)}M`, sub: 'All active agreements' },
          { label: 'Available Now', value: `$${(snapshot?.total_available_funding_m || 0).toFixed(0)}M`, sub: 'Drawable capacity' },
          { label: 'Coverage', value: `${(snapshot?.months_of_coverage || 0).toFixed(1)}mo`, sub: 'At current origination' },
          { label: 'Partners', value: snapshot?.active_partner_count || '—', sub: 'Active funding sources' },
          { label: 'Expiring 90d', value: `$${(snapshot?.expiring_90d_amount_m || 0).toFixed(0)}M`, sub: `${snapshot?.expiring_90d_pct?.toFixed(0) || 0}% of total` },
          { label: 'Diversification', value: `${(snapshot?.diversification_score || 0).toFixed(0)}`, sub: 'Diversity score / 100' },
        ].map(({ label, value, sub }) => (
          <div key={label} className="card text-center">
            <div className="text-xs text-text-muted mb-1">{label}</div>
            <div className="font-mono text-xl font-bold text-text-primary">{value}</div>
            <div className="text-xs text-text-muted mt-0.5">{sub}</div>
          </div>
        ))}
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        {/* Type Breakdown */}
        <div className="card">
          <div className="card-header">Funding by Type</div>
          <div className="flex items-center gap-4">
            <ResponsiveContainer width={140} height={140}>
              <PieChart>
                <Pie data={typeData} dataKey="value" cx="50%" cy="50%" innerRadius={35} outerRadius={60}>
                  {typeData.map((_, i) => (
                    <Cell key={i} fill={TYPE_COLORS[i % TYPE_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{ background: '#0f1526', border: '1px solid #1e2d4d', borderRadius: '8px' }}
                  formatter={(v: any) => `$${v}M`}
                />
              </PieChart>
            </ResponsiveContainer>
            <div className="flex-1 space-y-2">
              {typeData.map((d, i) => (
                <div key={d.name} className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <div className="w-2 h-2 rounded-full" style={{ background: TYPE_COLORS[i] }} />
                    <span className="text-xs text-text-secondary">{d.name}</span>
                  </div>
                  <span className="text-xs font-mono text-text-primary">${d.value?.toFixed(0)}M</span>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Coverage Scenarios */}
        <div className="card">
          <div className="card-header">Coverage Months by Growth Scenario</div>
          <ResponsiveContainer width="100%" height={140}>
            <BarChart data={coverageData} margin={{ top: 0, right: 0, bottom: 0, left: -20 }}>
              <CartesianGrid strokeDasharray="3 3" stroke="#1e2d4d" />
              <XAxis dataKey="scenario" tick={{ fill: '#4a5578', fontSize: 10 }} />
              <YAxis tick={{ fill: '#4a5578', fontSize: 10 }} />
              <Tooltip contentStyle={{ background: '#0f1526', border: '1px solid #1e2d4d', borderRadius: '8px' }} />
              <Bar dataKey="months" fill="#2563eb" name="Months Funded" />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Agreements Table */}
      <div className="card">
        <div className="card-header">Active Funding Agreements</div>
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead>
              <tr className="border-b border-border-default">
                {['Partner', 'Type', 'Status', 'Committed ($M)', 'Available ($M)', 'Committed?', 'Notes', 'Source'].map(h => (
                  <th key={h} className="text-left py-2 px-2 text-text-muted">{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {agreements.map((ag: any, i: number) => (
                <tr key={i} className="border-b border-border-default/50 hover:bg-background-hover">
                  <td className="py-2 px-2 font-semibold text-text-primary">{ag.partner_name}</td>
                  <td className="py-2 px-2">
                    <span className="badge badge-neutral">{ag.agreement_type?.replace(/_/g, ' ')}</span>
                  </td>
                  <td className="py-2 px-2">
                    <span className={clsx('font-medium capitalize', STATUS_COLORS[ag.status] || 'text-text-muted')}>
                      {ag.status?.replace(/_/g, ' ')}
                    </span>
                  </td>
                  <td className="py-2 px-2 font-mono text-accent-green">${ag.committed_amount?.toFixed(0)}</td>
                  <td className="py-2 px-2 font-mono">${ag.available_amount?.toFixed(0)}</td>
                  <td className="py-2 px-2">
                    <span className={clsx('badge', ag.is_committed ? 'badge-bullish' : 'badge-neutral')}>
                      {ag.is_committed ? 'Yes' : 'No'}
                    </span>
                  </td>
                  <td className="py-2 px-2 text-text-muted max-w-xs truncate">{ag.notes}</td>
                  <td className="py-2 px-2 text-text-muted">{ag.source}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Stress Indicators */}
      {stress && (
        <div className="card">
          <div className="card-header">Funding Stress Analysis</div>
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
            {[
              { label: 'Cliff Risk', value: stress.cliff_risk_level, severity: stress.cliff_severity_score },
              { label: 'Rollover Risk', value: stress.rollover_risk },
              { label: 'Concentration Risk', value: stress.concentration_risk },
            ].map(({ label, value, severity }) => (
              <div key={label} className="text-center">
                <div className="text-xs text-text-muted mb-1">{label}</div>
                <div className={clsx(
                  'font-bold capitalize text-lg',
                  value === 'low' || value === 'none' || value === 'distant' ? 'text-accent-green' :
                  value === 'moderate' || value === 'medium' ? 'text-accent-yellow' : 'text-accent-red'
                )}>
                  {value?.replace(/_/g, ' ')}
                </div>
                {severity !== undefined && (
                  <div className="text-xs text-text-muted mt-0.5">Score: {severity}/100</div>
                )}
              </div>
            ))}
          </div>
          <div className="mt-3 text-sm text-text-secondary">{stress.stress_summary}</div>
        </div>
      )}

      {/* Timeline */}
      {timelineData?.timeline && timelineData.timeline.length > 0 && (
        <div className="card">
          <div className="card-header">Funding Event Timeline</div>
          <div className="space-y-2 max-h-64 overflow-y-auto">
            {timelineData.timeline.filter((e: any) => e.is_future).slice(0, 10).map((event: any, i: number) => (
              <div key={i} className={clsx(
                'flex items-center gap-3 p-2 rounded-lg border',
                event.urgency === 'critical' ? 'border-accent-red/30 bg-accent-red/5' :
                event.urgency === 'warning' ? 'border-accent-yellow/20' : 'border-border-default'
              )}>
                <div className="flex-shrink-0 text-center min-w-16">
                  <div className="text-xs text-text-muted">{event.date}</div>
                  <div className={clsx(
                    'text-xs font-mono',
                    event.days_from_now < 90 ? 'text-accent-yellow' : 'text-text-secondary'
                  )}>
                    {event.days_from_now > 0 ? `${event.days_from_now}d` : 'past'}
                  </div>
                </div>
                <div className="flex-shrink-0">
                  <span className={clsx('badge', event.type === 'expiration' ? 'badge-warning' : 'badge-bullish')}>
                    {event.type}
                  </span>
                </div>
                <div className="flex-1 min-w-0">
                  <div className="text-sm text-text-primary truncate">{event.description}</div>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  )
}

export default FundingCenter
