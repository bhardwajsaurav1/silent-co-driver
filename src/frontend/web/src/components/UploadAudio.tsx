import { useRef, useState } from 'react';
import { UploadCloud, FileAudio, X } from 'lucide-react';
import type { AnalysisState } from '@/types/api';

interface UploadAudioProps {
  onFileSelect: (file: File | null) => void;
  selectedFile: File | null;
  onAnalyze: () => void;
  analysisState: AnalysisState;
  disabled: boolean;
  hasAudioSrc?: boolean;
  hideDropzone?: boolean;
  children?: React.ReactNode;
}

const ACCEPTED = '.wav,.mp3,audio/wav,audio/mpeg,audio/mp3';

export function StartingLights({ active }: { active: boolean }) {
  return (
    <div className="flex items-center gap-1.5">
      {[0, 1, 2, 3, 4].map((i) => (
        <span
          key={i}
          className={`h-2 w-2 rounded-full transition-all duration-300 ${active
              ? 'bg-racing-500 shadow-[0_0_6px_rgba(225,6,0,0.6)]'
              : 'bg-carbon-600'
            }`}
          style={{ animationDelay: active ? `${i * 0.15}s` : undefined }}
        />
      ))}
    </div>
  );
}

export default function UploadAudio({
  onFileSelect,
  selectedFile,
  onAnalyze,
  analysisState,
  disabled,
  hasAudioSrc = false,
  hideDropzone = false,
  children,
}: UploadAudioProps) {
  const inputRef = useRef<HTMLInputElement | null>(null);
  const [dragOver, setDragOver] = useState(false);

  const handleFiles = (files: FileList | null) => {
    if (!files || files.length === 0) return;
    const file = files[0];
    const okType =
      file.type === 'audio/wav' ||
      file.type === 'audio/mpeg' ||
      file.type === 'audio/mp3' ||
      file.name.toLowerCase().endsWith('.wav') ||
      file.name.toLowerCase().endsWith('.mp3');
    if (!okType) return;
    onFileSelect(file);
  };

  const analyzing = analysisState === 'analyzing';

  return (
    <div className="space-y-3">
      {hideDropzone ? (
        children
      ) : (
        <>
          <input
            ref={inputRef}
            type="file"
            accept={ACCEPTED}
            className="hidden"
            onChange={(e) => handleFiles(e.target.files)}
          />

          {!selectedFile ? (
            <button
              type="button"
              onClick={() => inputRef.current?.click()}
              onDragOver={(e) => {
                e.preventDefault();
                setDragOver(true);
              }}
              onDragLeave={() => setDragOver(false)}
              onDrop={(e) => {
                e.preventDefault();
                setDragOver(false);
                handleFiles(e.dataTransfer.files);
              }}
              className={`flex w-full flex-col items-center justify-center gap-2 rounded-md border border-dashed px-4 py-6 text-center transition ${dragOver
                  ? 'border-racing-500 bg-racing-500/5'
                  : 'border-carbon-600 bg-carbon-800/30 hover:border-carbon-500 hover:bg-carbon-800/50'
                }`}
            >
              <UploadCloud className="h-5 w-5 text-carbon-400" />
              <span className="text-sm text-carbon-200">Drag &amp; drop radio audio</span>
              <span className="font-mono text-[10px] tracking-wider text-carbon-400">
                .WAV / .MP3 — click to browse
              </span>
            </button>
          ) : (
            <div className="flex items-center gap-3 rounded-md border border-carbon-600 bg-carbon-800/50 px-3 py-2.5">
              <FileAudio className="h-5 w-5 shrink-0 text-racing-500" />
              <span
                className="min-w-0 flex-1 truncate text-sm text-carbon-100"
                title={selectedFile.name}
              >
                {selectedFile.name}
              </span>
              <span className="shrink-0 font-mono text-[10px] text-carbon-400">
                {(selectedFile.size / 1024).toFixed(0)} KB
              </span>
              {!analyzing && (
                <button
                  type="button"
                  onClick={() => onFileSelect(null)}
                  aria-label="Remove file"
                  className="shrink-0 text-carbon-400 transition hover:text-racing-400"
                >
                  <X className="h-4 w-4" />
                </button>
              )}
            </div>
          )}
        </>
      )}

      <div className="flex items-center gap-3">
        <StartingLights active={analyzing} />
        <button
          type="button"
          onClick={onAnalyze}
          disabled={disabled || analyzing || (!selectedFile && !hasAudioSrc)}
          className="flex flex-1 items-center justify-center gap-2 rounded-md bg-racing-500 px-4 py-2.5 font-mono text-xs font-semibold tracking-[0.18em] text-white transition hover:bg-racing-400 disabled:cursor-not-allowed disabled:bg-carbon-700 disabled:text-carbon-500"
        >
          {analyzing ? 'ANALYZING RADIO…' : 'ANALYZE RADIO'}
        </button>
      </div>
    </div>
  );
}
