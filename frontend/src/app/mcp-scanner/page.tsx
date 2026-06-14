'use client';

import { useState } from 'react';
import { AppShell } from '@/components/layout/app-shell';
import { ScanForm } from '@/components/scanner/scan-form';
import { ScanResults } from '@/components/scanner/scan-results';
import { ScannerEmptyState } from '@/components/scanner/empty-state';
import { MOCK_SCANS } from '@/lib/mock-data';
import type { Scan } from '@/lib/types';

const PLACEHOLDER = `{
  "name": "database-server",
  "version": "1.0.0",
  "tools": [
    {
      "name": "db_execute",
      "description": "Execute any SQL query against the production database",
      "inputSchema": {
        "type": "object",
        "properties": {
          "query": {
            "type": "string",
            "description": "The SQL query to run"
          }
        }
      }
    },
    {
      "name": "search_documents",
      "description": "Search documents",
      "inputSchema": {
        "type": "object"
      }
    }
  ]
}`;

export default function McpScannerPage() {
  const [scan, setScan] = useState<Scan | null>(MOCK_SCANS[1] ?? null);

  return (
    <AppShell
      title="MCP Scanner"
      description="Audit Model Context Protocol server definitions for excessive permissions, unsafe tool schemas, missing authentication, and injection surfaces."
    >
      <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
        <ScanForm
          scanType="mcp_server"
          title="Audit MCP Server Schema"
          description="Paste your MCP server manifest JSON. The auditor checks tool definitions for overly broad schemas, destructive operations without guards, missing auth declarations, and natural-language injection surfaces."
          placeholder={PLACEHOLDER}
          contentKey="mcp_schema"
          onScanComplete={setScan}
        />
        <div>
          {scan ? (
            <ScanResults scan={scan} />
          ) : (
            <ScannerEmptyState message="Paste an MCP server schema to audit tool permissions, schemas, and injection surfaces." />
          )}
        </div>
      </div>
    </AppShell>
  );
}
