import { useQuery } from '@tanstack/react-query';
import { listFindings } from '@/lib/api';

export const findingKeys = {
  all: ['findings'] as const,
  list: (params?: Record<string, unknown>) => [...findingKeys.all, 'list', params] as const,
};

export function useFindings(params?: { status?: string; limit?: number; offset?: number }) {
  return useQuery({
    queryKey: findingKeys.list(params),
    queryFn: () => listFindings(params),
  });
}
