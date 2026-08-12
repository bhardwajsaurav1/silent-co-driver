import { Mic, Brain } from 'lucide-react';

interface AnalyzingOverlayProps {
  visible: boolean;
}

export default function AnalyzingOverlay({ visible }: AnalyzingOverlayProps) {
  if (!visible) return null;

  return (
    <div className="animate-fade-in rounded-md border border-racing-500/40 bg-racing-500/5 p-4">
      <div className="space-y-2.5">
        <div className="flex items-center gap-2.5 text-sm text-carbon-200">
          <Mic className="h-3.5 w-3.5 text-carbon-400" />
          <span>Transcribing audio</span>
          <span className="ml-auto flex gap-1">
            <span className="h-1 w-1 animate-pulse-soft rounded-full bg-racing-500" />
            <span className="h-1 w-1 animate-pulse-soft rounded-full bg-racing-500 [animation-delay:0.2s]" />
            <span className="h-1 w-1 animate-pulse-soft rounded-full bg-racing-500 [animation-delay:0.4s]" />
          </span>
        </div>
        <div className="flex items-center gap-2.5 text-sm text-carbon-200">
          <Brain className="h-3.5 w-3.5 text-carbon-400" />
          <span>Detecting driver mood</span>
          <span className="ml-auto flex gap-1">
            <span className="h-1 w-1 animate-pulse-soft rounded-full bg-racing-500" />
            <span className="h-1 w-1 animate-pulse-soft rounded-full bg-racing-500 [animation-delay:0.2s]" />
            <span className="h-1 w-1 animate-pulse-soft rounded-full bg-racing-500 [animation-delay:0.4s]" />
          </span>
        </div>
      </div>
    </div>
  );
}
