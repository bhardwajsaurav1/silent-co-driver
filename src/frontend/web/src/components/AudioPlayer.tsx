import { useEffect, useRef, useState } from 'react';
import { Play, Pause, Volume2, VolumeX, Volume1 } from 'lucide-react';

interface AudioPlayerProps {
  src: string | null;
  filename: string;
}

function formatTime(seconds: number): string {
  if (!Number.isFinite(seconds) || seconds < 0) return '0:00';
  const m = Math.floor(seconds / 60);
  const s = Math.floor(seconds % 60);
  return `${m}:${s.toString().padStart(2, '0')}`;
}

// Static waveform bars — purely decorative, give a radio/broadcast feel
const WAVEFORM = [0.3, 0.5, 0.7, 0.4, 0.9, 0.6, 0.3, 0.8, 0.5, 0.4, 0.7, 0.6, 0.9, 0.3, 0.5, 0.7, 0.4, 0.6, 0.8, 0.5, 0.3, 0.7, 0.5, 0.4, 0.6, 0.9, 0.3, 0.5, 0.7, 0.4];

export default function AudioPlayer({ src, filename }: AudioPlayerProps) {
  const audioRef = useRef<HTMLAudioElement | null>(null);
  const [isPlaying, setIsPlaying] = useState(false);
  const [currentTime, setCurrentTime] = useState(0);
  const [duration, setDuration] = useState(0);
  const [volume, setVolume] = useState(1);
  const [muted, setMuted] = useState(false);

  useEffect(() => {
    const audio = audioRef.current;
    if (!audio) return;

    const onTime = () => setCurrentTime(audio.currentTime);
    const onMeta = () => setDuration(audio.duration || 0);
    const onEnd = () => setIsPlaying(false);
    const onPlay = () => setIsPlaying(true);
    const onPause = () => setIsPlaying(false);

    audio.addEventListener('timeupdate', onTime);
    audio.addEventListener('loadedmetadata', onMeta);
    audio.addEventListener('durationchange', onMeta);
    audio.addEventListener('ended', onEnd);
    audio.addEventListener('play', onPlay);
    audio.addEventListener('pause', onPause);

    return () => {
      audio.removeEventListener('timeupdate', onTime);
      audio.removeEventListener('loadedmetadata', onMeta);
      audio.removeEventListener('durationchange', onMeta);
      audio.removeEventListener('ended', onEnd);
      audio.removeEventListener('play', onPlay);
      audio.removeEventListener('pause', onPause);
    };
  }, []);

  useEffect(() => {
    setCurrentTime(0);
    setDuration(0);
    setIsPlaying(false);
  }, [src]);

  useEffect(() => {
    if (audioRef.current) {
      audioRef.current.volume = muted ? 0 : volume;
    }
  }, [volume, muted]);

  const isDummyAudio = !src || src.startsWith('data:audio/wav;base64');

  if (isDummyAudio) {
    return (
      <div className="flex flex-col items-center justify-center rounded-md border border-dashed border-carbon-700 bg-carbon-900/40 p-5 text-center">
        <VolumeX className="mb-1.5 h-5 w-5 text-carbon-500" />
        <p className="font-mono text-xs font-semibold text-carbon-300">
          {filename ? `${filename} (DATASET METADATA CLIP)` : 'NO AUDIO FILE LOADED'}
        </p>
        <p className="mt-1 font-mono text-[10px] text-carbon-500">
          {filename
            ? 'Clip metadata selected. Click ANALYZE RADIO to run backend inference, or switch to Upload Audio to play your own .wav/.mp3 file.'
            : 'Upload a .wav or .mp3 file below to preview audio.'}
        </p>
      </div>
    );
  }

  const togglePlay = () => {
    const audio = audioRef.current;
    if (!audio || !src) return;
    if (isPlaying) {
      audio.pause();
    } else {
      void audio.play();
    }
  };

  const seek = (e: React.ChangeEvent<HTMLInputElement>) => {
    const audio = audioRef.current;
    if (!audio || !src) return;
    const value = Number(e.target.value);
    audio.currentTime = value;
    setCurrentTime(value);
  };

  const progress = duration > 0 ? (currentTime / duration) * 100 : 0;
  const VolumeIcon = muted || volume === 0 ? VolumeX : volume < 0.5 ? Volume1 : Volume2;

  return (
    <div className="rounded-md border border-carbon-700 bg-carbon-800/50 p-3 sm:p-4">
      <audio ref={audioRef} src={src ?? undefined} preload="metadata" />

      {/* filename bar */}
      <div className="mb-3 flex items-center gap-2">
        <span className="h-1.5 w-1.5 shrink-0 rounded-full bg-racing-500" />
        <span className="truncate font-mono text-xs text-carbon-300" title={filename}>
          {filename || 'No audio loaded'}
        </span>
        {isPlaying && (
          <span className="ml-auto flex items-center gap-1 font-mono text-[9px] tracking-[0.16em] text-racing-400">
            <span className="h-1.5 w-1.5 animate-pulse-soft rounded-full bg-racing-500" />
            LIVE
          </span>
        )}
      </div>

      {/* waveform + seek */}
      <div className="relative mb-2">
        <div className="flex h-10 items-center gap-[2px] overflow-hidden rounded">
          {WAVEFORM.map((h, i) => {
            const barProgress = (i / WAVEFORM.length) * 100;
            const active = barProgress <= progress;
            return (
              <div
                key={i}
                className={`flex-1 rounded-sm transition-colors duration-150 ${active ? 'bg-racing-500' : 'bg-carbon-600'
                  }`}
                style={{ height: `${Math.max(h * 100, 20)}%` }}
              />
            );
          })}
        </div>
        <input
          type="range"
          min={0}
          max={duration || 0}
          step={0.01}
          value={currentTime}
          onChange={seek}
          disabled={!src}
          aria-label="Seek"
          className="player-range absolute inset-0 h-full w-full cursor-pointer appearance-none bg-transparent opacity-0 disabled:cursor-not-allowed"
        />
      </div>

      {/* controls row */}
      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={togglePlay}
          disabled={!src}
          aria-label={isPlaying ? 'Pause' : 'Play'}
          className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-racing-500 text-white transition hover:bg-racing-400 disabled:cursor-not-allowed disabled:bg-carbon-700 disabled:text-carbon-500"
        >
          {isPlaying ? (
            <Pause className="h-4 w-4" fill="currentColor" />
          ) : (
            <Play className="h-4 w-4 translate-x-0.5" fill="currentColor" />
          )}
        </button>

        <span className="w-10 shrink-0 font-mono text-[11px] tabular-nums text-carbon-300">
          {formatTime(currentTime)}
        </span>
        <div className="h-1 flex-1 rounded-full bg-carbon-600">
          <div
            className="h-full rounded-full bg-racing-500 transition-all duration-150"
            style={{ width: `${progress}%` }}
          />
        </div>
        <span className="w-10 shrink-0 font-mono text-[11px] tabular-nums text-carbon-400">
          {formatTime(duration)}
        </span>
      </div>

      {/* volume row */}
      <div className="mt-2.5 flex items-center gap-2">
        <button
          type="button"
          onClick={() => setMuted((m) => !m)}
          disabled={!src}
          aria-label={muted ? 'Unmute' : 'Mute'}
          className="text-carbon-400 transition hover:text-white disabled:text-carbon-600"
        >
          <VolumeIcon className="h-4 w-4" />
        </button>
        <input
          type="range"
          min={0}
          max={1}
          step={0.01}
          value={muted ? 0 : volume}
          onChange={(e) => {
            setVolume(Number(e.target.value));
            setMuted(false);
          }}
          disabled={!src}
          aria-label="Volume"
          className="player-range h-1 w-20 cursor-pointer appearance-none rounded-full bg-carbon-600 disabled:cursor-not-allowed"
          style={{
            background: `linear-gradient(to right, #9a9aa3 ${(muted ? 0 : volume) * 100}%, #34343a ${(muted ? 0 : volume) * 100}%)`,
          }}
        />
      </div>

      <style>{`
        .player-range::-webkit-slider-thumb {
          -webkit-appearance: none;
          appearance: none;
          width: 12px;
          height: 12px;
          border-radius: 50%;
          background: #fff;
          cursor: pointer;
          box-shadow: 0 0 0 2px rgba(225,6,0,0.4);
        }
        .player-range::-moz-range-thumb {
          width: 12px;
          height: 12px;
          border: none;
          border-radius: 50%;
          background: #fff;
          cursor: pointer;
          box-shadow: 0 0 0 2px rgba(225,6,0,0.4);
        }
        .player-range:disabled::-webkit-slider-thumb { background: #6b6b75; box-shadow: none; }
        .player-range:disabled::-moz-range-thumb { background: #6b6b75; box-shadow: none; }
      `}</style>
    </div>
  );
}
