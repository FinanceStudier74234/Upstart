/**
 * UPST Intelligence Platform - TypeScript Type Definitions
 */

export interface Quote {
  ticker: string
  price: number
  prev_close: number
  day_change: number
  day_change_pct: number
  day_open: number
  day_high: number
  day_low: number
  volume: number
  avg_volume_3m: number
  market_cap: number
  week_52_high: number
  week_52_low: number
  relative_volume: number
  timestamp: string
  source: string
}

export interface Returns {
  '1d'?: number
  '5d'?: number
  '1m'?: number
  '3m'?: number
  '6m'?: number
  ytd?: number
  '1y'?: number
  '2y'?: number
  timestamp?: string
}

export interface TechnicalSnapshot {
  ticker: string
  timeframe: string
  timestamp: string
  current_price: number
  sma_20: number
  sma_50: number
  sma_100: number
  sma_200: number
  ema_9: number
  ema_21: number
  rsi_14: number
  rsi_signal: string
  macd: number
  macd_signal: number
  macd_hist: number
  macd_bullish: boolean
  stoch_k: number
  stoch_d: number
  atr_14: number
  atr_pct: number
  bb_upper: number
  bb_middle: number
  bb_lower: number
  bb_pct_b: number
  volume_ratio: number
  avg_volume_20d: number
  trend_regime: string
  trend_strength: number
  momentum_regime: string
  price_vs_sma20_pct: number
  price_vs_sma50_pct: number
  price_vs_sma200_pct: number
  support_levels: number[]
  resistance_levels: number[]
  buy_zones: Array<{ level: number; type: string; quality: string }>
  trim_zones: Array<{ level: number; type: string; quality: string }>
  stop_level: number
  stop_pct: number
  risk_reward: number
  technical_score: number
  chart_data: OHLCVBar[]
}

export interface OHLCVBar {
  date?: string
  datetime?: string
  open: number
  high: number
  low: number
  close: number
  volume: number
  sma20?: number
  sma50?: number
  sma200?: number
  rsi?: number
  vwap?: number
  bb_upper?: number
  bb_lower?: number
}

export interface IntelligenceScores {
  funding_strength: number
  origination_momentum: number
  macro_pressure: number
  credit_stress: number
  valuation_attractiveness: number
  options_sentiment: number
  technical_strength: number
}

export interface CompositeScore {
  score: number
  grade: string
  recommendation: string
  confidence: string
  interpretation: string
  contributions: Record<string, { score: number; weight: number; contribution: number }>
}

export interface OptionsAnalysis {
  spot: number
  expirations: string[]
  put_call_metrics: {
    total_call_volume: number
    total_put_volume: number
    total_call_oi: number
    total_put_oi: number
    pc_ratio_volume: number
    pc_ratio_oi: number
    call_wall_strike: number
    put_wall_strike: number
    top_call_oi_strikes: number[]
    top_put_oi_strikes: number[]
    options_sentiment: string
  }
  iv_metrics: {
    avg_iv: number
    avg_call_iv: number
    avg_put_iv: number
    iv_rank: number
    iv_percentile: number
    premium_signal: string
    expected_move_1w: number
    expected_move_1m: number
    expected_move_1w_pct: number
    expected_move_1m_pct: number
    iv_skew: number
  }
  max_pain: {
    max_pain: number
    distance_from_spot_pct: number
  }
  unusual_activity: UnusualActivity[]
  gamma_exposure: {
    net_gex: number
    dealer_positioning: string
    market_stabilizing: boolean
    gex_flip_point?: number
  }
  trade_recommendations: {
    best_calls: OptionsTrade[]
    best_puts: OptionsTrade[]
    best_bull_spreads: OptionsSpread[]
    best_bear_spreads: OptionsSpread[]
  }
  oi_heatmap: OIHeatmapRow[]
  flow_bias: string
  squeeze_risk: { squeeze_score: number; squeeze_level: string }
  options_score: number
  timestamp: string
}

export interface UnusualActivity {
  type: 'call' | 'put'
  strike: number
  expiration: string
  volume: number
  open_interest: number
  vol_oi_ratio: number
  implied_volatility: number
  moneyness_pct: number
  premium_spent: number
  mark: number
  signal: 'bullish' | 'bearish'
  conviction: 'high' | 'medium'
}

export interface OptionsTrade {
  type: string
  strike: number
  expiration: string
  mark: number
  breakeven: number
  breakeven_pct_move: number
  delta: number
  gamma: number
  theta_per_day: number
  iv_pct: number
  moneyness_pct: number
  prob_profit: number
  max_loss_pct: number
  max_gain_pct?: number
  risk_per_contract: number
  days_to_expiry: number
  conviction: string
}

export interface OptionsSpread {
  type: string
  long_strike: number
  short_strike: number
  expiration: string
  net_debit: number
  max_profit: number
  max_loss: number
  risk_reward: number
  breakeven: number
  breakeven_pct: number
  days_to_expiry: number
}

export interface OIHeatmapRow {
  strike: number
  call_oi: number
  put_oi: number
  call_vol: number
  put_vol: number
  call_iv: number
  put_iv: number
}

export interface FundingAgreement {
  partner_name: string
  agreement_type: string
  status: string
  committed_amount: number
  available_amount: number
  expiring_90d_pct?: number
  expiration_date?: string
  is_committed: boolean
  notes: string
  source: string
}

export interface FundingSnapshot {
  total_committed_funding_m: number
  total_available_funding_m: number
  active_agreement_count: number
  active_partner_count: number
  expiring_90d_amount_m: number
  expiring_90d_pct: number
  months_of_coverage: number
  coverage_ratio: number
  forward_flow_m: number
  warehouse_m: number
  abs_m: number
  forward_flow_pct: number
  diversification_score: number
  top3_concentration_pct: number
  active_agreements: FundingAgreement[]
  warnings: Array<{ level: string; message: string }>
  has_critical_warning: boolean
}

export interface MacroData {
  timestamp: string
  source: string
  indicators: Record<string, { value: number | null; name: string; available: boolean }>
  derived: {
    real_rate?: number
    yield_curve_slope?: number
    rate_environment: string
    credit_stress_level: string
    consumer_health: string
  }
}

export interface TradeDecision {
  timestamp: string
  action: string
  conviction: string
  confidence: string
  composite_score: number
  recommendation_summary: string
  rationale: string[]
  price_levels: {
    current_price: number
    entry: {
      immediate: number
      pullback_entry: number
      deep_pullback_entry: number
      accumulation_range: [number, number]
    }
    targets: {
      near_term: number
      mid_term: number
      bull_case: number
      max_pain_magnet?: number
    }
    exits: { trim_zone_1: number; trim_zone_2: number; full_exit: number }
    risk_management: { stop_aggressive: number; stop_standard: number; atr: number; atr_pct: number }
    risk_reward: { to_near_target: number; to_mid_target: number }
  }
  options_context: {
    directional_strategy: string
    preferred_structure: string
    iv_environment: { rank: number; signal: string; expected_move_1m: number }
    best_calls: OptionsTrade[]
    best_puts: OptionsTrade[]
    notes: string[]
  }
  special_conditions: Array<{
    type: string
    severity: string
    message: string
    action_implication: string
  }>
  signals: Record<string, { signal: string; score: number; reasons: string[] }>
  probability_forecasts: {
    current_price: number
    composite_score: number
    forecasts: Record<string, {
      bull_probability: number
      base_probability: number
      bear_probability: number
      bull_price: number
      base_price: number
      bear_price: number
      iv_implied_em_pct: number
      bull_scenario: string
      base_scenario: string
      bear_scenario: string
    }>
    key_catalysts: string[]
    key_risks: string[]
  }
}

export interface ValuationScenario {
  label: string
  description: string
  revenue_yr1_m: number
  revenue_yr2_m: number
  revenue_yr3_m: number
  target_ev_rev_multiple: number
  target_price: number
  upside_pct: number
}

export interface NewsArticle {
  title: string
  content: string
  source: string
  url?: string
  published_at: string
  sentiment_class: string
  sentiment_score: number
  relevance_score: number
}

export type Recommendation = 'strong_buy' | 'buy' | 'buy_on_pullback' | 'hold' |
  'hold_reduce_risk' | 'reduce' | 'sell' | 'avoid'

export type TrendRegime = 'strong_uptrend' | 'uptrend' | 'sideways_bullish' |
  'sideways' | 'sideways_bearish' | 'downtrend' | 'strong_downtrend' | 'unknown'
