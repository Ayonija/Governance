import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { listScans, getScan, submitScan } from '@/lib/api';
import type { SubmitScanRequest } from '@/lib/types';

export const scanKeys = {
  all: ['scans'] as const,
  list: (params?: Record<string, unknown>) => [...scanKeys.all, 'list', params] as const,
  detail: (id: string) => [...scanKeys.all, 'detail', id] as const,
};

export function useScans(params?: { type?: string; status?: string; limit?: number; offset?: number }) {
  return useQuery({
    queryKey: scanKeys.list(params),
    queryFn: () => listScans(params),
  });
}

export function useScan(id: string) {
  return useQuery({
    queryKey: scanKeys.detail(id),
    queryFn: () => getScan(id),
    enabled: Boolean(id),
  });
}

export function useSubmitScan() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: SubmitScanRequest) => submitScan(body),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: scanKeys.all });
    },
  });
}
