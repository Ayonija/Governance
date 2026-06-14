'use client';

import { useState } from 'react';
import { Send, Loader2, Sparkles } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Label } from '@/components/ui/label';
import { Textarea } from '@/components/ui/textarea';
import { Input } from '@/components/ui/input';
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from '@/components/ui/select';
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from '@/components/ui/card';
import { useSubmitScan } from '@/hooks/use-scans';
import type { ScanType, Scan } from '@/lib/types';

const POLICY_OPTIONS = [
  { id: 'owasp-llm-top10', label: 'OWASP LLM Top 10' },
  { id: 'gdpr', label: 'GDPR' },
  { id: 'soc2', label: 'SOC 2' },
  { id: 'iso27001', label: 'ISO 27001' },
];

interface ScanFormProps {
  scanType: ScanType;
  title: string;
  description: string;
  placeholder: string;
  contentKey: string;
  onScanComplete: (scan: Scan) => void;
}

export function ScanForm({
  scanType,
  title,
  description,
  placeholder,
  contentKey,
  onScanComplete,
}: ScanFormProps) {
  const [content, setContent] = useState('');
  const [policy, setPolicy] = useState('owasp-llm-top10');
  const [environment, setEnvironment] = useState<'development' | 'staging' | 'production'>('development');
  const [serviceName, setServiceName] = useState('');
  const [author, setAuthor] = useState('');
  const [error, setError] = useState<string | null>(null);

  const submit = useSubmitScan();

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    if (!content.trim()) {
      setError('Content is required.');
      return;
    }
    setError(null);

    // Show the in-progress state immediately while the scan runs.
    onScanComplete({
      id: `pending-${Date.now()}`,
      type: scanType,
      status: 'running',
      risk_score: null,
      submitted_at: new Date().toISOString(),
      completed_at: null,
      duration_ms: null,
      severity_summary: null,
      findings: null,
      approval: null,
      is_duplicate: false,
    });

    try {
      const scan = await submit.mutateAsync({
        type: scanType,
        content: { [contentKey]: content },
        policy_ids: [policy],
        metadata: {
          service_name: serviceName,
          environment,
          author,
          git_ref: '',
        },
      });
      onScanComplete(scan);
    } catch {
      setError('Scan failed to complete. Please try again.');
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">{title}</CardTitle>
        <CardDescription>{description}</CardDescription>
      </CardHeader>
      <CardContent>
        <form onSubmit={handleSubmit} className="space-y-4">
          {/* Main content area */}
          <div className="space-y-1.5">
            <div className="flex items-center justify-between">
              <Label htmlFor="content">
                {scanType === 'prompt' ? 'Prompt Text' : scanType === 'mcp_server' ? 'MCP Server Schema (JSON)' : 'Workflow Definition (YAML / JSON)'}
              </Label>
              <button
                type="button"
                onClick={() => setContent(placeholder)}
                className="flex items-center gap-1 rounded-md px-1.5 py-0.5 text-[11px] font-medium text-violet-400 transition-colors hover:bg-violet-500/10 hover:text-violet-300"
              >
                <Sparkles className="h-3 w-3" /> Load example
              </button>
            </div>
            <Textarea
              id="content"
              placeholder={placeholder}
              value={content}
              onChange={e => setContent(e.target.value)}
              onKeyDown={e => {
                if ((e.metaKey || e.ctrlKey) && e.key === 'Enter') {
                  e.currentTarget.form?.requestSubmit();
                }
              }}
              spellCheck={false}
              className="min-h-[240px] font-mono text-sm leading-relaxed"
            />
            <div className="flex justify-end">
              <span className="text-[10px] tabular-nums text-muted-foreground">
                {content.length.toLocaleString()} chars · ⌘⏎ to scan
              </span>
            </div>
          </div>

          {error && (
            <p className="text-xs text-red-400">{error}</p>
          )}

          {/* Policy selection */}
          <div className="space-y-1.5">
            <Label>Policy Pack</Label>
            <Select value={policy} onValueChange={setPolicy}>
              <SelectTrigger>
                <SelectValue />
              </SelectTrigger>
              <SelectContent>
                {POLICY_OPTIONS.map(p => (
                  <SelectItem key={p.id} value={p.id}>{p.label}</SelectItem>
                ))}
              </SelectContent>
            </Select>
          </div>

          {/* Metadata */}
          <div className="grid grid-cols-2 gap-3">
            <div className="space-y-1.5">
              <Label htmlFor="service">Service Name</Label>
              <Input
                id="service"
                placeholder="e.g. payments-agent"
                value={serviceName}
                onChange={e => setServiceName(e.target.value)}
              />
            </div>
            <div className="space-y-1.5">
              <Label>Environment</Label>
              <Select value={environment} onValueChange={v => setEnvironment(v as typeof environment)}>
                <SelectTrigger>
                  <SelectValue />
                </SelectTrigger>
                <SelectContent>
                  <SelectItem value="development">Development</SelectItem>
                  <SelectItem value="staging">Staging</SelectItem>
                  <SelectItem value="production">Production</SelectItem>
                </SelectContent>
              </Select>
            </div>
            <div className="col-span-2 space-y-1.5">
              <Label htmlFor="author">Author / Git SHA (optional)</Label>
              <Input
                id="author"
                placeholder="e.g. maya@company.com"
                value={author}
                onChange={e => setAuthor(e.target.value)}
              />
            </div>
          </div>

          <Button
            type="submit"
            className="w-full gap-2"
            disabled={submit.isPending || !content.trim()}
          >
            {submit.isPending ? (
              <>
                <Loader2 className="h-4 w-4 animate-spin" /> Submitting…
              </>
            ) : (
              <>
                <Send className="h-4 w-4" /> Run Scan
              </>
            )}
          </Button>
        </form>
      </CardContent>
    </Card>
  );
}
