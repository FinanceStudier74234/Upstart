/**
 * UPST Intelligence Platform - API Client
 * Handles all backend API calls with caching and error handling.
 */
import axios from 'axios'

const BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

export const apiClient = axios.create({
  baseURL: BASE_URL,
  timeout: 30000,
  headers: { 'Content-Type': 'application/json' },
})

// Request interceptor
apiClient.interceptors.request.use((config) => {
  config.params = { ...config.params, _t: Date.now() } // Cache bust
  return config
})

// Response interceptor
apiClient.interceptors.response.use(
  (response) => response.data,
  (error) => {
    console.error('API Error:', error.response?.data || error.message)
    return Promise.reject(error)
  }
)

// Helper: typed GET returning any (interceptor extracts .data at runtime)
const get = (url: string, params?: object): Promise<any> =>
  apiClient.get(url, params) as unknown as Promise<any>

// ─── API Functions ────────────────────────────────────────────────────────────

export const api = {
  // Dashboard
  getDashboard: (): Promise<any> => get('/api/dashboard'),

  // Market
  getQuote: (): Promise<any> => get('/api/market/quote'),
  getReturns: (): Promise<any> => get('/api/market/returns'),
  getOHLCV: (period = '1y', interval = '1d', withIndicators = true): Promise<any> =>
    get('/api/market/ohlcv', { params: { period, interval, with_indicators: withIndicators } }),
  getTechnical: (timeframe = '1d'): Promise<any> =>
    get('/api/market/technical', { params: { timeframe } }),
  getMultiTimeframe: (): Promise<any> => get('/api/market/multi-timeframe'),
  getIntraday: (interval = '5m'): Promise<any> =>
    get('/api/market/intraday', { params: { interval } }),
  getPeers: (): Promise<any> => get('/api/market/peers'),
  getShortInterest: (): Promise<any> => get('/api/market/short-interest'),
  getAllMarket: (): Promise<any> => get('/api/market/all'),

  // Options
  getOptionsChain: (expiration?: string): Promise<any> =>
    get('/api/options/chain', { params: expiration ? { expiration } : {} }),
  getOptionsAnalysis: (): Promise<any> => get('/api/options/analysis'),
  getMaxPain: (): Promise<any> => get('/api/options/max-pain'),
  getUnusualActivity: (): Promise<any> => get('/api/options/unusual-activity'),
  getIVSurface: (): Promise<any> => get('/api/options/iv-surface'),
  getOIHeatmap: (): Promise<any> => get('/api/options/oi-heatmap'),
  getOptionsTradeIdeas: (): Promise<any> => get('/api/options/trade-ideas'),
  getExpectedMove: (): Promise<any> => get('/api/options/expected-move'),

  // Fundamentals
  getFundamentals: (): Promise<any> => get('/api/fundamentals/summary'),
  getEarnings: (): Promise<any> => get('/api/fundamentals/earnings'),
  getOrigination: (): Promise<any> => get('/api/fundamentals/origination'),
  getSecFilings: (): Promise<any> => get('/api/fundamentals/sec-filings'),
  getRevenueHistory: (): Promise<any> => get('/api/fundamentals/revenue-history'),

  // Funding
  getFundingSnapshot: (): Promise<any> => get('/api/funding/snapshot'),
  getFundingAgreements: (): Promise<any> => get('/api/funding/agreements'),
  getFundingTimeline: (): Promise<any> => get('/api/funding/timeline'),

  // Macro
  getMacroSnapshot: (): Promise<any> => get('/api/macro/snapshot'),
  getRates: (): Promise<any> => get('/api/macro/rates'),
  getCreditConditions: (): Promise<any> => get('/api/macro/credit'),
  getConsumerData: (): Promise<any> => get('/api/macro/consumer'),
  getMacroImpact: (): Promise<any> => get('/api/macro/upst-impact'),

  // Scores
  getAllScores: (): Promise<any> => get('/api/scores/all'),
  getScoreExplanation: (): Promise<any> => get('/api/scores/explanation'),

  // Decisions
  getRecommendation: (): Promise<any> => get('/api/decisions/recommendation'),
  getPriceLevels: (): Promise<any> => get('/api/decisions/price-levels'),
  getProbabilityForecasts: (): Promise<any> => get('/api/decisions/probability-forecasts'),
  getOptionsStrategy: (): Promise<any> => get('/api/decisions/options-strategy'),
  getSpecialConditions: (): Promise<any> => get('/api/decisions/special-conditions'),
  getTargetPriceCalc: (targetPrice: number): Promise<any> =>
    get('/api/decisions/target-price-calculator', { params: { target_price: targetPrice } }),
  getRatesSimulator: (rateBps: number): Promise<any> =>
    get('/api/decisions/rates-simulator', { params: { rate_change_bps: rateBps } }),

  // News
  getNewsFeed: (): Promise<any> => get('/api/news/feed'),
  getSentiment: (): Promise<any> => get('/api/news/sentiment'),
  getNewsAlerts: (): Promise<any> => get('/api/news/alerts'),

  // Valuation
  getValuationScenarios: (): Promise<any> => get('/api/valuation/scenarios'),
  getPeerMultiples: (): Promise<any> => get('/api/valuation/peers'),
  getRatesSensitivity: (): Promise<any> => get('/api/valuation/rates-sensitivity'),
  getOriginationHistory: (): Promise<any> => get('/api/valuation/origination-history'),
}

export default api
