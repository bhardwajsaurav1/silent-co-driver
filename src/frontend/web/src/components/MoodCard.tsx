import type { StressLabel } from '@/types/api';

interface MoodCardProps {
  stressLabel: StressLabel;
}

const MOOD_CONFIG: Record<
  StressLabel,
  { accent: string; text: string; ring: string; bg: string; dot: string; glow: string }
> = {
  STRESSED: {
    accent: 'border-racing-500/60',
    text: 'text-racing-400',
    ring: 'shadow-glow-red',
    bg: 'bg-racing-500/5',
    dot: 'bg-racing-500',
    glow: 'shadow-[0_0_24px_-6px_rgba(225,6,0,0.5)]',
  },
  TIRED: {
    accent: 'border-amber-500/50',
    text: 'text-amber-400',
    ring: '',
    bg: 'bg-amber-500/5',
    dot: 'bg-amber-500',
    glow: 'shadow-[0_0_24px_-6px_rgba(245,158,11,0.4)]',
  },
  CALM: {
    accent: 'border-emerald-500/50',
    text: 'text-emerald-400',
    ring: '',
    bg: 'bg-emerald-500/5',
    dot: 'bg-emerald-500',
    glow: 'shadow-[0_0_24px_-6px_rgba(16,185,129,0.4)]',
  },
};

export default function MoodCard({ stressLabel }: MoodCardProps) {
  const cfg = MOOD_CONFIG[stressLabel];

  return (
    <div
      className={`flex flex-col items-center justify-center rounded-md border ${cfg.accent} ${cfg.bg} ${cfg.ring} ${cfg.glow} px-4 py-4 transition-all duration-500`}
    >
      <span className="mb-1.5 flex items-center gap-2 font-mono text-[10px] tracking-[0.2em] text-carbon-400">
        <span className={`h-1.5 w-1.5 rounded-full ${cfg.dot}`} />
        DETECTED MOOD
      </span>
      <span
        key={stressLabel}
        className={`animate-fade-in font-mono text-3xl font-bold tracking-[0.12em] sm:text-4xl ${cfg.text}`}
      >
        {stressLabel}
      </span>
    </div>
  );
}
