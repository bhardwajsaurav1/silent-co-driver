import { useState } from 'react';
import { ChevronDown, Terminal, RefreshCw, Check, X } from 'lucide-react';
import { API_URL, checkHealth } from '@/services/api';
import type { BackendStatus } from '@/types/api';

interface AdvancedPanelProps {
  rawResponse: object | null;
  backendStatus: BackendStatus;
}

function syntaxHighlight(json: string): string {
  return json
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(
      /("(\\u[a-zA-Z0-9]{4}|\\[^u]|[^\\"])*"(\s*:)?|\b(true|false|null)\b|-?\d+\.?\d*)/g,
      (match) => {
        let cls = 'text-emerald-400'; // number
        if (/^"/.test(match)) {
          cls = /:$/.test(match) ? 'text-carbon-300' : 'text-amber-300'; // key vs string
        } else if (/true|false/.test(match)) {
          cls = 'text-blue-400';
        } else if (/null/.test(match)) {
          cls = 'text-carbon-500';
        }
        return `<span class="${cls}">${match}</span>`;
      },
    );
}

export default function AdvancedPanel({ rawResponse, backendStatus }: AdvancedPanelProps) {
  const [open, setOpen] = useState(false);
  const [checking, setChecking] = useState(false);
  const [checkResult, setCheckResult] = useState<BackendStatus | null>(null);

  const runCheck = async () => {
    setChecking(true);
    setCheckResult(null);
    const ok = await checkHealth();
    setCheckResult(ok ? 'connected' : 'disconnected');
    setChecking(false);
  };

  const jsonStr = rawResponse ? JSON.stringify(rawResponse, null, 2) : null;

  return (
    <div className="rounded-lg border border-carbon-700 bg-carbon-900/50">
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        className="flex w-full items-center justify-between gap-3 px-4 py-3 text-left sm:px-5"
      >
        <div className="flex items-center gap-2.5">
          <Terminal className="h-4 w-4 text-carbon-400" />
          <span className="font-mono text-[11px] font-semibold tracking-[0.2em] text-carbon-300">
            ADVANCED / DEVELOPER
          </span>
        </div>
        <ChevronDown
          className={`h-4 w-4 text-carbon-400 transition-transform duration-200 ${
            open ? 'rotate-180' : ''
          }`}
        />
      </button>

      {open && (
        <div className="animate-fade-in space-y-4 border-t border-carbon-700/60 px-4 py-4 sm:px-5">
          {/* Backend URL */}
          <div>
            <p className="mb-1 font-mono text-[10px] tracking-[0.16em] text-carbon-500">
              BACKEND URL
            </p>
            <div className="flex items-center gap-2 rounded-md border border-carbon-700 bg-carbon-950 px-3 py-2">
              <span className="truncate font-mono text-xs text-carbon-200">{API_URL}</span>
            </div>
          </div>

          {/* Connection check */}
          <div>
            <p className="mb-1 font-mono text-[10px] tracking-[0.16em] text-carbon-500">
              CONNECTION CHECK
            </p>
            <div className="flex items-center gap-3">
              <button
                type="button"
                onClick={runCheck}
                disabled={checking}
                className="flex items-center gap-2 rounded-md border border-carbon-600 bg-carbon-800 px-3 py-1.5 font-mono text-[11px] tracking-wider text-carbon-200 transition hover:border-carbon-500 disabled:opacity-50"
              >
                {checking ? (
                  <RefreshCw className="h-3.5 w-3.5 animate-spin" />
                ) : (
                  <RefreshCw className="h-3.5 w-3.5" />
                )}
                CHECK CONNECTION
              </button>
              {checkResult && (
                <span className="flex items-center gap-1.5 font-mono text-[11px]">
                  {checkResult === 'connected' ? (
                    <>
                      <Check className="h-3.5 w-3.5 text-emerald-400" />
                      <span className="text-emerald-400">CONNECTED</span>
                    </>
                  ) : (
                    <>
                      <X className="h-3.5 w-3.5 text-racing-400" />
                      <span className="text-racing-400">OFFLINE</span>
                    </>
                  )}
                </span>
              )}
              <span className="font-mono text-[10px] text-carbon-500">
                Current: {backendStatus === 'connected' ? 'connected' : backendStatus === 'checking' ? 'checking…' : 'offline'}
              </span>
            </div>
          </div>

          {/* Raw API response */}
          <div>
            <p className="mb-1 font-mono text-[10px] tracking-[0.16em] text-carbon-500">
              RAW API RESPONSE
            </p>
            {jsonStr ? (
              <pre className="scrollbar-thin max-h-64 overflow-auto rounded-md border border-carbon-700 bg-carbon-950 p-3 font-mono text-xs leading-relaxed">
                <code dangerouslySetInnerHTML={{ __html: syntaxHighlight(jsonStr) }} />
              </pre>
            ) : (
              <p className="rounded-md border border-carbon-700 bg-carbon-950 p-3 font-mono text-xs text-carbon-500">
                No analysis response yet. Run ANALYZE RADIO to see the raw backend JSON.
              </p>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
