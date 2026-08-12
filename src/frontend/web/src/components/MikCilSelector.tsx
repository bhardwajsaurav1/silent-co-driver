import { Database, FileAudio, Info } from 'lucide-react';
import type { MikCilClip } from '@/data/demoData';

interface MikCilSelectorProps {
  clips: MikCilClip[];
  selectedClip: MikCilClip;
  onSelectClip: (clip: MikCilClip) => void;
  disabled?: boolean;
}

export default function MikCilSelector({
  clips,
  selectedClip,
  onSelectClip,
  disabled = false,
}: MikCilSelectorProps) {
  return (
    <div className="space-y-3">
      {/* Dropdown Selector */}
      <div className="space-y-1.5">
        <label className="flex items-center gap-1.5 font-mono text-[10px] font-semibold tracking-wider text-carbon-400">
          <Database className="h-3 w-3 text-racing-400" />
          <span>SELECT MIKCIL DATASET CLIP</span>
        </label>
        <select
          value={selectedClip.id}
          onChange={(e) => {
            const found = clips.find((c) => c.id === e.target.value);
            if (found) onSelectClip(found);
          }}
          disabled={disabled}
          className="w-full rounded-md border border-carbon-600 bg-carbon-800/80 px-3 py-2.5 font-mono text-xs text-carbon-100 outline-none transition hover:border-carbon-500 focus:border-racing-500 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {clips.map((clip) => (
            <option key={clip.id} value={clip.id} className="bg-carbon-900 text-carbon-100">
              {clip.driverInfo.code} — {clip.grandPrix} ({clip.filename})
            </option>
          ))}
        </select>
      </div>

      {/* Selected Clip Card Metadata */}
      <div className="rounded-md border border-carbon-700 bg-carbon-900/60 p-3">
        <div className="flex items-center justify-between gap-2 border-b border-carbon-800 pb-2">
          <div className="flex items-center gap-2">
            <FileAudio className="h-4 w-4 text-racing-500" />
            <span className="font-mono text-xs font-bold text-carbon-100">
              {selectedClip.driverInfo.name} ({selectedClip.driverInfo.code})
            </span>
          </div>
          <span className="rounded bg-carbon-800 px-2 py-0.5 font-mono text-[10px] text-racing-400">
            {selectedClip.grandPrix}
          </span>
        </div>

        <div className="mt-2.5 space-y-1.5">
          <div className="flex items-center justify-between text-[11px]">
            <span className="font-mono text-carbon-400">Filename:</span>
            <span className="font-mono text-carbon-200">{selectedClip.filename}</span>
          </div>
          <div className="flex items-center justify-between text-[11px]">
            <span className="font-mono text-carbon-400">Dataset Source:</span>
            <span className="font-mono text-carbon-200">MikCil/f1-team-radio ({selectedClip.duration})</span>
          </div>

          {/* Reference Transcript Preview */}
          <div className="mt-2 rounded border border-carbon-800 bg-carbon-950/70 p-2">
            <span className="block font-mono text-[9px] uppercase tracking-wider text-carbon-400">
              Reference Transcription:
            </span>
            <p className="mt-0.5 text-xs italic text-carbon-300">
              &quot;{selectedClip.referenceTranscript}&quot;
            </p>
          </div>
        </div>
      </div>

      {/* Info notice */}
      <div className="flex items-center gap-2 rounded bg-carbon-800/40 px-2.5 py-1.5 text-[10px] text-carbon-400">
        <Info className="h-3.5 w-3.5 shrink-0 text-carbon-400" />
        <span>Click <strong>ANALYZE RADIO</strong> below to process this dataset clip with the AI backend.</span>
      </div>
    </div>
  );
}
