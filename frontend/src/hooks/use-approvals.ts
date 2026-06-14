import { useMutation, useQueryClient } from '@tanstack/react-query';
import { approveApproval, rejectApproval } from '@/lib/api';
import { scanKeys } from './use-scans';

export function useApproveApproval() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, rationale }: { id: string; rationale?: string }) =>
      approveApproval(id, { rationale }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: scanKeys.all });
    },
  });
}

export function useRejectApproval() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, rationale }: { id: string; rationale?: string }) =>
      rejectApproval(id, { rationale }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: scanKeys.all });
    },
  });
}
