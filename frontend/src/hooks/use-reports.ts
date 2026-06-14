import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { listReports, generateReport } from '@/lib/api';
import type { GenerateReportRequest } from '@/lib/types';

export const reportKeys = {
  all: ['reports'] as const,
  list: () => [...reportKeys.all, 'list'] as const,
};

export function useReports() {
  return useQuery({
    queryKey: reportKeys.list(),
    queryFn: listReports,
  });
}

export function useGenerateReport() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (body: GenerateReportRequest) => generateReport(body),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: reportKeys.all });
    },
  });
}
