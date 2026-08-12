import type { DriverInfo } from '@/data/demoData';

interface DriverCardProps {
  driver: DriverInfo | null;
}

export default function DriverCard({ driver }: DriverCardProps) {
  if (!driver) {
    return (
      <div className="flex items-center gap-4">
        <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded-md border border-dashed border-carbon-700 bg-carbon-800/40 font-mono text-xl font-bold text-carbon-600">
          ?
        </div>
        <div className="min-w-0">
          <p className="font-mono text-[10px] tracking-[0.2em] text-carbon-400">DRIVER</p>
          <p className="truncate text-lg font-bold tracking-wide text-carbon-300">NO DRIVER SELECTED</p>
          <div className="mt-0.5 flex items-center gap-2">
            <span className="rounded border border-carbon-700 bg-carbon-800/60 px-1.5 py-0.5 font-mono text-xs font-semibold tracking-wider text-carbon-400">
              PENDING
            </span>
            <span className="truncate text-xs text-carbon-500">Upload audio or select a MikCil clip</span>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="flex items-center gap-4">
      <div className="flex h-14 w-14 shrink-0 items-center justify-center rounded-md border border-carbon-600 bg-carbon-800 font-mono text-xl font-bold text-racing-500">
        {driver.number}
      </div>
      <div className="min-w-0">
        <p className="font-mono text-[10px] tracking-[0.2em] text-carbon-400">DRIVER</p>
        <p className="truncate text-lg font-bold tracking-wide text-white">{driver.name}</p>
        <div className="mt-0.5 flex items-center gap-2">
          <span className="rounded bg-racing-500/15 px-1.5 py-0.5 font-mono text-xs font-semibold tracking-wider text-racing-400">
            {driver.code}
          </span>
          <span className="truncate text-xs text-carbon-400">{driver.team}</span>
        </div>
      </div>
    </div>
  );
}
