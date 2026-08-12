import { Radio } from 'lucide-react';
import type { BackendStatus } from '@/types/api';

interface HeaderProps {
  status: BackendStatus;
}

export default function Header({ status }: HeaderProps) {
  const connected = status === 'connected';
  const checking = status === 'checking';

  const statusText = checking
    ? 'CHECKING BACKEND…'
    : connected
      ? 'BACKEND CONNECTED'
      : 'BACKEND OFFLINE — DEMO MODE';

  const dotClass = checking
    ? 'bg-amber-400'
    : connected
      ? 'bg-emerald-400'
      : 'bg-racing-500';

  return (
    <header className="sticky top-0 z-30 border-b border-carbon-700/60 bg-carbon-950/85 backdrop-blur-md">
      <div className="mx-auto max-w-6xl px-4 sm:px-6">
        <div className="flex h-16 items-center justify-between gap-4">
          <div className="flex min-w-0 items-center gap-3">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-md bg-racing-500 shadow-glow-red">
              <Radio className="h-5 w-5 text-white" strokeWidth={2.5} />
            </div>
            <div className="min-w-0">
              <h1 className="truncate font-mono text-base font-bold tracking-[0.18em] text-white sm:text-lg">
                SILENT CO-DRIVER
              </h1>
              <p className="truncate font-mono text-[10px] tracking-[0.22em] text-carbon-300 sm:text-[11px]">
                F1 DRIVER RADIO MOOD ANALYSIS
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2.5 rounded-full border border-carbon-700 bg-carbon-900/80 px-3 py-1.5">
            <span
              className={`h-2 w-2 rounded-full ${dotClass} ${checking ? 'animate-pulse-soft' : ''}`}
            />
            <span className="hidden font-mono text-[10px] tracking-[0.16em] text-carbon-200 sm:inline">
              {statusText}
            </span>
          </div>
        </div>
      </div>
    </header>
  );
}
