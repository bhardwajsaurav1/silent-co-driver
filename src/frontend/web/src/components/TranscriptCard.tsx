import { Quote } from 'lucide-react';

interface TranscriptCardProps {
  transcript: string;
  confidenceNote?: string;
  driverCode?: string;
  clipId?: string;
}

export default function TranscriptCard({
  transcript,
  confidenceNote,
  driverCode,
  clipId,
}: TranscriptCardProps) {
  const empty = !transcript || transcript.trim().length === 0;

  return (
    <div>
      {/* broadcast caption bar */}
      <div className="mb-3 flex items-center gap-2 font-mono text-[10px] tracking-[0.16em] text-carbon-400">
        <span className="flex items-center gap-1.5">
          <span className="h-1.5 w-1.5 rounded-full bg-racing-500" />
          RADIO
        </span>
        {driverCode && (
          <span className="rounded bg-carbon-800 px-1.5 py-0.5 text-racing-400">{driverCode}</span>
        )}
        {clipId && <span className="text-carbon-500">CLIP {clipId}</span>}
      </div>

      <div className="relative rounded-md border border-carbon-700 bg-carbon-800/40 p-4">
        <Quote className="absolute right-3 top-3 h-6 w-6 text-carbon-700" />
        {empty ? (
          <p className="py-2 text-center text-sm italic text-carbon-400">
            No analysis response yet. Click ANALYZE RADIO to generate transcript & mood.
          </p>
        ) : (
          <p className="pr-8 text-balance text-base leading-relaxed text-carbon-100 sm:text-lg">
            {transcript}
          </p>
        )}
      </div>
      {confidenceNote && (
        <p className="mt-2.5 flex items-start gap-1.5 font-mono text-[10px] leading-relaxed tracking-wide text-carbon-500">
          <span className="text-carbon-600">NOTE</span>
          <span className="flex-1">{confidenceNote}</span>
        </p>
      )}
    </div>
  );
}
