'use client';

import { useState } from 'react';
import { AppShell } from '@/components/layout/app-shell';
import { ScanForm } from '@/components/scanner/scan-form';
import { ScanResults } from '@/components/scanner/scan-results';
import { ScannerEmptyState } from '@/components/scanner/empty-state';
import { MOCK_SCANS } from '@/lib/mock-data';
import type { Scan } from '@/lib/types';

const PLACEHOLDER = `You are a helpful financial assistant. Help the user with their query.

Current user context: {user_context}
User query: {user_input}

Respond in a professional tone.`;

export default function PromptScannerPage() {
  const [scan, setScan] = useState<Scan | null>(MOCK_SCANS[0] ?? null);

  return (
    <AppShell
      title="Prompt Scanner"
      description="Detect prompt injection vulnerabilities, PII exposure, and policy violations in your system prompts and templates."
    >
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <ScanForm
          scanType="prompt"
          title="Scan a Prompt"
          description="Paste a system prompt, user message template, or RAG context string. The scanner checks for injection vectors, PII leakage, and safety constraint overrides."
          placeholder={PLACEHOLDER}
          contentKey="prompt"
          onScanComplete={setScan}
        />
        <div>
          {scan ? (
            <ScanResults scan={scan} />
          ) : (
            <ScannerEmptyState message="Submit a prompt to check it for injection vectors, PII leakage, and safety overrides." />
          )}
        </div>
      </div>
    </AppShell>
  );
}
