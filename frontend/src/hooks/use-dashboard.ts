import { useQuery } from '@tanstack/react-query';
import { getDashboardStats, getRiskTrend } from '@/lib/api';

export function useDashboardStats() {
  return useQuery({
    queryKey: ['dashboard', 'stats'],
    queryFn: getDashboardStats,
    refetchInterval: 30_000,
  });
}

export function useRiskTrend() {
  return useQuery({
    queryKey: ['dashboard', 'risk-trend'],
    queryFn: getRiskTrend,
    staleTime: 5 * 60_000,
  });
}
