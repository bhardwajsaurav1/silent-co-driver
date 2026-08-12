interface EmotionMetricsProps {
  arousal: number;
  valence: number;
  dominance: number;
}

interface Metric {
  label: string;
  value: number;
  color: string;
}

function MetricBar({ label, value, color }: Metric) {
  const pct = Math.max(0, Math.min(1, value)) * 100;

  return (
    <div className="flex items-center gap-3">
      <span className="w-20 shrink-0 font-mono text-[10px] tracking-[0.16em] text-carbon-400">
        {label}
      </span>
      <div className="h-1.5 flex-1 overflow-hidden rounded-full bg-carbon-700">
        <div
          className="h-full rounded-full transition-all duration-700 ease-out"
          style={{ width: `${pct}%`, backgroundColor: color }}
        />
      </div>
      <span className="w-14 shrink-0 text-right font-mono text-xs tabular-nums text-carbon-100">
        {value.toFixed(3)}
      </span>
    </div>
  );
}

export default function EmotionMetrics({ arousal, valence, dominance }: EmotionMetricsProps) {
  return (
    <div className="space-y-3">
      <MetricBar label="AROUSAL" value={arousal} color="#e10600" />
      <MetricBar label="VALENCE" value={valence} color="#3b82f6" />
      <MetricBar label="DOMINANCE" value={dominance} color="#a3e635" />
    </div>
  );
}
