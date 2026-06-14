'use client';

import { useState } from 'react';
import { AppShell } from '@/components/layout/app-shell';
import { ScanForm } from '@/components/scanner/scan-form';
import { ScanResults } from '@/components/scanner/scan-results';
import { ScannerEmptyState } from '@/components/scanner/empty-state';
import { MOCK_SCANS } from '@/lib/mock-data';
import type { Scan } from '@/lib/types';

const PLACEHOLDER = `# LangGraph-style workflow definition (YAML)
name: outreach_agent
max_iterations: null  # ← no loop guard
nodes:
  - id: planner
    type: llm
    model: claude-sonnet-4-6
  - id: send_email
    type: tool
    tool: email.send
    requires_confirmation: false  # ← no hitl checkpoint
  - id: post_slack
    type: tool
    tool: slack.post_message
edges:
  - from: planner
    to: send_email
  - from: send_email
    to: post_slack`;

export default function AgentScannerPage() {
  const [scan, setScan] = useState<Scan | null>(MOCK_SCANS[2] ?? null);

  return (
    <AppShell
      title="Agent Scanner"
      description="Analyse OpenAI Agents SDK workflows, LangGraph graphs, and custom agent definitions for unsafe patterns, missing guardrails, and compliance gaps."
    >
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <ScanForm
          scanType="agent_workflow"
          title="Scan an Agent Workflow"
          description="Paste a workflow definition in YAML or JSON. The scanner checks for unbounded loops, missing human-in-the-loop checkpoints, unsafe tool calls, and output validation gaps."
          placeholder={PLACEHOLDER}
          contentKey="workflow_definition"
          onScanComplete={setScan}
        />
        <div>
          {scan ? (
            <ScanResults scan={scan} />
          ) : (
            <ScannerEmptyState message="Submit a workflow definition to check for unbounded loops, missing checkpoints, and unsafe tool calls." />
          )}
        </div>
      </div>
    </AppShell>
  );
}
