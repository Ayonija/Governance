'use client';

import { useState } from 'react';
import { CheckCircle, XCircle, Clock } from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { cn, formatRelativeTime, approvalStatusBg } from '@/lib/utils';
import { useApproveApproval, useRejectApproval } from '@/hooks/use-approvals';
import type { ApprovalDetail } from '@/lib/types';

interface ApprovalQueueCardProps {
  approvals: ApprovalDetail[];
}

function ApprovalRow({ approval }: { approval: ApprovalDetail }) {
  const [rationale, setRationale] = useState('');
  const approve = useApproveApproval();
  const reject = useRejectApproval();

  const isPending = approval.status === 'pending';

  return (
    <div className="flex items-start gap-3 rounded-md border border-border p-3">
      <Clock className={cn('mt-0.5 h-4 w-4 shrink-0', isPending ? 'text-amber-400' : 'text-muted-foreground')} />
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2">
          <p className="text-xs font-medium text-foreground truncate">
            Scan {approval.scan_id.slice(0, 8)}…
          </p>
          <Badge
            variant="outline"
            className={cn('text-[10px] capitalize shrink-0', approvalStatusBg(approval.status))}
          >
            {approval.status}
          </Badge>
        </div>
        <p className="text-[11px] text-muted-foreground mt-0.5">
          Requires: {approval.required_role} · {formatRelativeTime(approval.created_at)}
        </p>
        {approval.rationale && (
          <p className="mt-1 text-[11px] text-muted-foreground italic">&ldquo;{approval.rationale}&rdquo;</p>
        )}
      </div>
      {isPending && (
        <div className="flex shrink-0 gap-1.5">
          <Button
            size="sm"
            variant="ghost"
            className="h-7 w-7 p-0 text-emerald-400 hover:bg-emerald-500/10"
            onClick={() => approve.mutate({ id: approval.id, rationale })}
            disabled={approve.isPending}
          >
            <CheckCircle className="h-4 w-4" />
          </Button>
          <Button
            size="sm"
            variant="ghost"
            className="h-7 w-7 p-0 text-red-400 hover:bg-red-500/10"
            onClick={() => reject.mutate({ id: approval.id, rationale: 'Rejected from dashboard' })}
            disabled={reject.isPending}
          >
            <XCircle className="h-4 w-4" />
          </Button>
        </div>
      )}
    </div>
  );
}

export function ApprovalQueueCard({ approvals }: ApprovalQueueCardProps) {
  const pending = approvals.filter(a => a.status === 'pending');

  return (
    <Card>
      <CardHeader className="pb-2">
        <div className="flex items-center justify-between">
          <CardTitle className="text-sm font-semibold">Approval Queue</CardTitle>
          {pending.length > 0 && (
            <Badge className="h-5 min-w-5 rounded-full bg-amber-500 px-1.5 text-[10px] text-white">
              {pending.length}
            </Badge>
          )}
        </div>
      </CardHeader>
      <CardContent className="space-y-2">
        {approvals.length === 0 ? (
          <p className="text-xs text-muted-foreground">No pending approvals.</p>
        ) : (
          approvals.map(a => <ApprovalRow key={a.id} approval={a} />)
        )}
      </CardContent>
    </Card>
  );
}
