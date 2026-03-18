/**
 * UPST Intelligence Platform - React Query Hooks
 * Handles all data fetching with auto-refresh and caching.
 */
import { useQuery } from '@tanstack/react-query'
import api from '../api/client'

const REFRESH = {
  REALTIME: 15 * 1000,    // 15s
  FAST: 30 * 1000,        // 30s
  MEDIUM: 60 * 1000,      // 1 min
  SLOW: 5 * 60 * 1000,    // 5 min
  STATIC: 15 * 60 * 1000, // 15 min
}

export const useQuote = () =>
  useQuery({ queryKey: ['quote'], queryFn: api.getQuote, refetchInterval: REFRESH.REALTIME })

export const useReturns = () =>
  useQuery({ queryKey: ['returns'], queryFn: api.getReturns, refetchInterval: REFRESH.FAST })

export const useDashboard = () =>
  useQuery({ queryKey: ['dashboard'], queryFn: api.getDashboard, refetchInterval: REFRESH.FAST })

export const useOHLCV = (period = '1y', interval = '1d') =>
  useQuery({
    queryKey: ['ohlcv', period, interval],
    queryFn: () => api.getOHLCV(period, interval),
    refetchInterval: interval.includes('m') ? REFRESH.REALTIME : REFRESH.FAST,
  })

export const useTechnical = (timeframe = '1d') =>
  useQuery({
    queryKey: ['technical', timeframe],
    queryFn: () => api.getTechnical(timeframe),
    refetchInterval: REFRESH.FAST,
  })

export const useMultiTimeframe = () =>
  useQuery({ queryKey: ['multi-tf'], queryFn: api.getMultiTimeframe, refetchInterval: REFRESH.MEDIUM })

export const useIntraday = (interval = '5m') =>
  useQuery({
    queryKey: ['intraday', interval],
    queryFn: () => api.getIntraday(interval),
    refetchInterval: REFRESH.REALTIME,
  })

export const usePeers = () =>
  useQuery({ queryKey: ['peers'], queryFn: api.getPeers, refetchInterval: REFRESH.MEDIUM })

export const useOptionsAnalysis = () =>
  useQuery({ queryKey: ['options-analysis'], queryFn: api.getOptionsAnalysis, refetchInterval: REFRESH.FAST })

export const useOptionsChain = (expiration?: string) =>
  useQuery({
    queryKey: ['options-chain', expiration],
    queryFn: () => api.getOptionsChain(expiration),
    refetchInterval: REFRESH.FAST,
  })

export const useMaxPain = () =>
  useQuery({ queryKey: ['max-pain'], queryFn: api.getMaxPain, refetchInterval: REFRESH.MEDIUM })

export const useUnusualActivity = () =>
  useQuery({ queryKey: ['unusual-activity'], queryFn: api.getUnusualActivity, refetchInterval: REFRESH.MEDIUM })

export const useOIHeatmap = () =>
  useQuery({ queryKey: ['oi-heatmap'], queryFn: api.getOIHeatmap, refetchInterval: REFRESH.MEDIUM })

export const useOptionsTradeIdeas = () =>
  useQuery({ queryKey: ['options-trades'], queryFn: api.getOptionsTradeIdeas, refetchInterval: REFRESH.MEDIUM })

export const useExpectedMove = () =>
  useQuery({ queryKey: ['expected-move'], queryFn: api.getExpectedMove, refetchInterval: REFRESH.MEDIUM })

export const useFundamentals = () =>
  useQuery({ queryKey: ['fundamentals'], queryFn: api.getFundamentals, refetchInterval: REFRESH.STATIC })

export const useOrigination = () =>
  useQuery({ queryKey: ['origination'], queryFn: api.getOrigination, refetchInterval: REFRESH.STATIC })

export const useFundingSnapshot = () =>
  useQuery({ queryKey: ['funding'], queryFn: api.getFundingSnapshot, refetchInterval: REFRESH.STATIC })

export const useFundingTimeline = () =>
  useQuery({ queryKey: ['funding-timeline'], queryFn: api.getFundingTimeline, refetchInterval: REFRESH.STATIC })

export const useMacroSnapshot = () =>
  useQuery({ queryKey: ['macro'], queryFn: api.getMacroSnapshot, refetchInterval: REFRESH.SLOW })

export const useMacroImpact = () =>
  useQuery({ queryKey: ['macro-impact'], queryFn: api.getMacroImpact, refetchInterval: REFRESH.SLOW })

export const useAllScores = () =>
  useQuery({ queryKey: ['scores'], queryFn: api.getAllScores, refetchInterval: REFRESH.FAST })

export const useRecommendation = () =>
  useQuery({ queryKey: ['recommendation'], queryFn: api.getRecommendation, refetchInterval: REFRESH.FAST })

export const usePriceLevels = () =>
  useQuery({ queryKey: ['price-levels'], queryFn: api.getPriceLevels, refetchInterval: REFRESH.FAST })

export const useProbabilityForecasts = () =>
  useQuery({ queryKey: ['probabilities'], queryFn: api.getProbabilityForecasts, refetchInterval: REFRESH.MEDIUM })

export const useSpecialConditions = () =>
  useQuery({ queryKey: ['conditions'], queryFn: api.getSpecialConditions, refetchInterval: REFRESH.FAST })

export const useNewsFeed = () =>
  useQuery({ queryKey: ['news'], queryFn: api.getNewsFeed, refetchInterval: REFRESH.SLOW })

export const useSentiment = () =>
  useQuery({ queryKey: ['sentiment'], queryFn: api.getSentiment, refetchInterval: REFRESH.SLOW })

export const useValuationScenarios = () =>
  useQuery({ queryKey: ['valuation'], queryFn: api.getValuationScenarios, refetchInterval: REFRESH.STATIC })

export const usePeerMultiples = () =>
  useQuery({ queryKey: ['peers-valuation'], queryFn: api.getPeerMultiples, refetchInterval: REFRESH.STATIC })

export const useRatesSensitivity = () =>
  useQuery({ queryKey: ['rates-sensitivity'], queryFn: api.getRatesSensitivity, refetchInterval: REFRESH.STATIC })

export const useOriginationHistory = () =>
  useQuery({ queryKey: ['origination-history'], queryFn: api.getOriginationHistory, refetchInterval: REFRESH.STATIC })
