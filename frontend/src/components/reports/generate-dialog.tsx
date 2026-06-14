'use client';

import { useState } from 'react';
import { FileText, Loader2 } from 'lucide-react';
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from '@/components/ui/dialog';
import { Button } from '@/components/ui/button';
import { Label } from '@/components/ui/label';
import { Input } from '@/components/ui/input';
import { useScans } from '@/hooks/use-scans';
import { useGenerateReport } from '@/hooks/use-reports';

export function GenerateReportDialog() {
  const [open, setOpen] = useState(false);
  const [title, setTitle] = useState('');
  const [selectedScans, setSelectedScans] = useState<string[]>([]);

  const { data: scansData } = useScans({ status: 'complete', limit: 20 });
  const generate = useGenerateReport();

  const completedScans = scansData?.items ?? [];

  function toggleScan(id: string) {
    setSelectedScans(prev =>
      prev.includes(id) ? prev.filter(s => s !== id) : [...prev, id],
    );
  }

  async function handleGenerate() {
    if (!title.trim() || selectedScans.length === 0) return;
    await generate.mutateAsync({
      scan_ids: selectedScans,
      title,
      policy_ids: ['owasp-llm-top10'],
    });
    setOpen(false);
    setTitle('');
    setSelectedScans([]);
  }

  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger asChild>
        <Button className="gap-2">
          <FileText className="h-4 w-4" /> Generate Report
        </Button>
      </DialogTrigger>
      <DialogContent className="sm:max-w-md">
        <DialogHeader>
          <DialogTitle>Generate Governance Report</DialogTitle>
          <DialogDescription>
            Select completed scans to include in the report. The report will aggregate all findings
            and map them to the active policy packs.
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4">
          <div className="space-y-1.5">
            <Label htmlFor="report-title">Report Title</Label>
            <Input
              id="report-title"
              placeholder="e.g. Q2 AI Security Review"
              value={title}
              onChange={e => setTitle(e.target.value)}
            />
          </div>

          <div className="space-y-1.5">
            <Label>Select Scans ({selectedScans.length} selected)</Label>
            <div className="max-h-48 space-y-1.5 overflow-y-auto rounded-md border border-border p-2">
              {completedScans.length === 0 ? (
                <p className="py-4 text-center text-xs text-muted-foreground">No completed scans yet.</p>
              ) : (
                completedScans.map(scan => (
                  <label
                    key={scan.id}
                    className="flex cursor-pointer items-center gap-3 rounded-sm px-2 py-1.5 hover:bg-accent"
                  >
                    <input
                      type="checkbox"
                      checked={selectedScans.includes(scan.id)}
                      onChange={() => toggleScan(scan.id)}
                      className="h-3.5 w-3.5 accent-primary"
                    />
                    <div className="flex-1 min-w-0">
                      <p className="text-xs font-medium text-foreground truncate capitalize">
                        {scan.type.replace('_', ' ')} scan
                      </p>
                      <p className="text-[10px] text-muted-foreground">
                        Risk: {scan.risk_score ?? '—'} · {new Date(scan.submitted_at).toLocaleDateString()}
                      </p>
                    </div>
                  </label>
                ))
              )}
            </div>
          </div>
        </div>

        <DialogFooter>
          <Button variant="outline" onClick={() => setOpen(false)}>Cancel</Button>
          <Button
            onClick={handleGenerate}
            disabled={generate.isPending || !title.trim() || selectedScans.length === 0}
            className="gap-2"
          >
            {generate.isPending ? (
              <><Loader2 className="h-4 w-4 animate-spin" /> Generating…</>
            ) : (
              'Generate'
            )}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
