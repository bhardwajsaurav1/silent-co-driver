import { useState } from 'react';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Dot,
} from 'recharts';
import type { LapDataPoint } from '@/data/demoData';
import type { StressLabel } from '@/types/api';

interface LapTimeChartProps {
  data: LapDataPoint[];
}

const MOOD_COLOR: Record<StressLabel, string> = {
  STRESSED: '#e10600',
  TIRED: '#f59e0b',
  CALM: '#10b981',
};

function formatSeconds(s: number): string {
  const m = Math.floor(s / 60);
  const ms = (s % 60).toFixed(3).padStart(6, '0');
  return `${m}:${ms}`;
}

interface TooltipPayload {
  payload: LapDataPoint;
}
interface ChartTooltipProps {
  active?: boolean;
  payload?: TooltipPayload[];
}

function ChartTooltip({ active, payload }: ChartTooltipProps) {
  if (!active || !payload || payload.length === 0) return null;
  const point = payload[0].payload;
  const radioEvent = point.radioEvent;

  return (
    <div className="rounded-md border border-carbon-600 bg-carbon-900/95 px-3 py-2.5 shadow-xl">
      <p className="mb-1.5 font-mono text-[11px] font-semibold tracking-wider text-white">
        {point.label}
      </p>
      <p className="font-mono text-[11px] text-carbon-300">
        Lap time: <span className="text-carbon-100">{point.display}</span>
      </p>
      {radioEvent && (
        <div className="mt-1.5 space-y-1 border-t border-carbon-700 pt-1.5">
          <p className="font-mono text-[10px] tracking-wider text-racing-400">RADIO EVENT LAP</p>
          <p className="flex items-center gap-1.5 font-mono text-[11px]">
            <span
              className="h-1.5 w-1.5 rounded-full"
              style={{ backgroundColor: MOOD_COLOR[radioEvent.stress_label] }}
            />
            <span className="text-carbon-400">Mood:</span>
            <span style={{ color: MOOD_COLOR[radioEvent.stress_label] }}>
              {radioEvent.stress_label}
            </span>
          </p>
          <p className="font-mono text-[10px] leading-relaxed text-carbon-300">
            Radio: "{radioEvent.transcript}"
          </p>
        </div>
      )}
    </div>
  );
}

export default function LapTimeChart({ data }: LapTimeChartProps) {
  const [activeLap, setActiveLap] = useState<number | null>(null);
  const eventPoints = data.filter((point) => point.radioEvent);
  const fastest = data.length > 0 ? data.reduce((best, point) => (point.seconds < best.seconds ? point : best)) : null;
  const slowest = data.length > 0 ? data.reduce((worst, point) => (point.seconds > worst.seconds ? point : worst)) : null;

  if (data.length === 0) {
    return (
      <div className="flex h-56 items-center justify-center rounded border border-dashed border-carbon-700 font-mono text-[10px] tracking-wider text-carbon-500 sm:h-64">
        NO LAP DATA AVAILABLE FOR THIS DRIVER
      </div>
    );
  }

  return (
    <div className="w-full">
      <div className="h-56 w-full sm:h-64">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart
            data={data}
            margin={{ top: 10, right: 16, left: 4, bottom: 4 }}
            onMouseLeave={() => setActiveLap(null)}
          >
            <CartesianGrid stroke="#26262b" strokeDasharray="3 3" vertical={false} />
            <XAxis
              dataKey="lap"
              tick={{ fill: '#9a9aa3', fontSize: 11, fontFamily: 'JetBrains Mono' }}
              tickLine={{ stroke: '#34343a' }}
              axisLine={{ stroke: '#34343a' }}
              tickFormatter={(v: number) => `L${v}`}
            />
            <YAxis
              domain={['dataMin - 0.3', 'dataMax + 0.3']}
              tick={{ fill: '#9a9aa3', fontSize: 11, fontFamily: 'JetBrains Mono' }}
              tickLine={false}
              axisLine={false}
              tickFormatter={(v: number) => formatSeconds(v)}
              width={64}
            />
            <Tooltip content={<ChartTooltip />} cursor={{ stroke: '#4a4a52', strokeWidth: 1 }} />
            <Line
              type="monotone"
              dataKey="seconds"
              stroke="#e10600"
              strokeWidth={2}
              dot={(props: { cx?: number; cy?: number; payload?: LapDataPoint }) => {
                const { cx, cy, payload } = props;
                if (cx == null || cy == null || !payload) return <g />;
                const isEvent = !!payload.radioEvent;
                const isActive = activeLap === payload.lap;
                const color = isEvent ? MOOD_COLOR[payload.radioEvent!.stress_label] : '#e10600';
                if (isEvent) {
                  return (
                    <g
                      onMouseEnter={() => setActiveLap(payload.lap)}
                      style={{ cursor: 'pointer' }}
                    >
                      <circle cx={cx} cy={cy} r={9} fill={color} fillOpacity={0.14} />
                      <circle
                        cx={cx}
                        cy={cy}
                        r={7}
                        fill="none"
                        stroke={color}
                        strokeOpacity={0.75}
                        strokeWidth={1.5}
                      />
                      <circle
                        cx={cx}
                        cy={cy}
                        r={5}
                        fill={color}
                        stroke={isActive ? '#fff' : '#0a0a0d'}
                        strokeWidth={isActive ? 2 : 1}
                      />
                    </g>
                  );
                }
                return (
                  <Dot
                    cx={cx}
                    cy={cy}
                    r={3}
                    fill={color}
                    stroke={isActive ? '#fff' : '#0a0a0d'}
                    strokeWidth={isActive ? 2 : 1}
                    style={{ cursor: 'pointer', transition: 'r 0.15s' }}
                    onMouseEnter={() => setActiveLap(payload.lap)}
                  />
                );
              }}
              activeDot={{
                r: 6,
                fill: '#e10600',
                stroke: '#fff',
                strokeWidth: 2,
              }}
            />

          </LineChart>
        </ResponsiveContainer>
      </div>

      {fastest && slowest && (
        <div className="mt-3 grid grid-cols-1 gap-1.5 border-t border-carbon-700/60 pt-2.5 font-mono text-[10px] tracking-wider text-carbon-400 sm:grid-cols-2">
          <span>
            Fastest: <strong className="font-medium text-carbon-200">L{fastest.lap} · {fastest.display}</strong>
          </span>
          <span>
            Slowest: <strong className="font-medium text-carbon-200">L{slowest.lap} · {slowest.display}</strong>
          </span>
          {eventPoints.map((point) => (
            <span key={point.lap} className="text-racing-400 sm:col-span-2">
              Radio event: <strong className="font-medium">L{point.lap} · {point.display}</strong>
            </span>
          ))}
        </div>
      )}

      {eventPoints.length > 0 && (
        <div className="mt-2 flex flex-wrap items-center gap-x-4 gap-y-1 font-mono text-[10px] tracking-wider text-carbon-400">
          <span className="flex items-center gap-1.5">
            <span className="h-2 w-2 rounded-full bg-racing-500" /> STRESSED
          </span>
          <span className="flex items-center gap-1.5">
            <span className="h-2 w-2 rounded-full bg-amber-500" /> TIRED
          </span>
          <span className="flex items-center gap-1.5">
            <span className="h-2 w-2 rounded-full bg-emerald-500" /> CALM
          </span>
          <span className="text-carbon-600">● radio event lap</span>
        </div>
      )}
    </div>
  );
}
