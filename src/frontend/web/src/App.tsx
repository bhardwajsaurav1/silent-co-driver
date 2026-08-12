import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  User,
  Radio as RadioIcon,
  FileText,
  HeartPulse,
  Gauge,
  Timer,
  AlertTriangle,
  Sparkles,
} from 'lucide-react';
import Header from '@/components/Header';
import SectionCard from '@/components/SectionCard';
import DriverCard from '@/components/DriverCard';
import AudioPlayer from '@/components/AudioPlayer';
import UploadAudio from '@/components/UploadAudio';
import TranscriptCard from '@/components/TranscriptCard';
import MoodCard from '@/components/MoodCard';
import EmotionMetrics from '@/components/EmotionMetrics';
import LapTimeChart from '@/components/LapTimeChart';
import AnalyzingOverlay from '@/components/AnalyzingOverlay';
import AdvancedPanel from '@/components/AdvancedPanel';
import { checkHealth, analyzeAudio } from '@/services/api';
import type {
  AnalysisState,
  AnalysisResult,
  BackendStatus,
} from '@/types/api';
import {
  DEMO_DRIVER,
  DEMO_ANALYSIS,
  DEMO_AUDIO_URL,
  DEMO_FILENAME,
  AVAILABLE_DRIVERS,
  DEMO_DRIVER_LAP_SERIES,
  type LapDataPoint,
} from '@/data/demoData';

function getLapNumber(filename: string): number | null {
  const match = filename.match(/lap[-_ ]?(\d+)/i);
  return match ? Number(match[1]) : null;
}

function App() {
  const [backendStatus, setBackendStatus] = useState<BackendStatus>('checking');
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [audioSrc, setAudioSrc] = useState<string | null>(DEMO_AUDIO_URL);
  const [audioFilename, setAudioFilename] = useState<string>(DEMO_FILENAME);
  const [analysisState, setAnalysisState] = useState<AnalysisState>('idle');
  const [result, setResult] = useState<AnalysisResult>(DEMO_ANALYSIS);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [rawResponse, setRawResponse] = useState<object | null>(null);
  const [selectedDriverCode, setSelectedDriverCode] = useState<string>(DEMO_DRIVER.code);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      const ok = await checkHealth();
      if (!cancelled) setBackendStatus(ok ? 'connected' : 'disconnected');
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  const isDemo = result?.isDemo ?? true;

  const lapSeries = DEMO_DRIVER_LAP_SERIES[selectedDriverCode];
  const lapSourceLabel = lapSeries
    ? lapSeries.source === 'openf1'
      ? 'OPENF1 DATA'
      : 'DEMO LAP DATA'
    : 'NO LAP DATA';
  const radioEventLap = getLapNumber(audioFilename);

  const lapData: LapDataPoint[] = useMemo(() => {
    const base = lapSeries?.laps ?? [];
    const shouldAttachRadioEvent =
      selectedDriverCode === DEMO_DRIVER.code && radioEventLap !== null && result !== null;

    if (!shouldAttachRadioEvent) return base;

    return base.map((point) =>
      point.lap === radioEventLap
        ? {
          ...point,
          radioEvent: {
            stress_label: result.stress_label,
            transcript: result.transcript,
          },
        }
        : point,
    );
  }, [lapSeries, radioEventLap, result, selectedDriverCode]);

  const handleFileSelect = useCallback((file: File | null) => {
    setSelectedFile(file);
    setErrorMsg(null);
    if (file) {
      setAudioSrc(URL.createObjectURL(file));
      setAudioFilename(file.name);
    } else {
      setAudioSrc(DEMO_AUDIO_URL);
      setAudioFilename(DEMO_FILENAME);
    }
  }, []);

  const handleAnalyze = useCallback(async () => {
    let fileToAnalyze = selectedFile;
    if (!fileToAnalyze) {
      if (!audioSrc) {
        setErrorMsg('Please upload a valid audio file.');
        return;
      }
      try {
        const fetchRes = await fetch(audioSrc);
        const blob = await fetchRes.blob();
        fileToAnalyze = new File([blob], audioFilename || 'clip.wav', {
          type: blob.type || 'audio/wav',
        });
      } catch (e) {
        setErrorMsg('Unable to process the selected audio clip.');
        return;
      }
    }
    setAnalysisState('analyzing');
    setErrorMsg(null);
    try {
      const clipId = `clip-${Date.now()}`;
      const res = await analyzeAudio(fileToAnalyze, clipId, selectedDriverCode || DEMO_DRIVER.code);
      setResult({
        clip_id: res.clip_id,
        driver: res.driver || selectedDriverCode,
        transcript: res.transcript,
        arousal: res.arousal,
        valence: res.valence,
        dominance: res.dominance,
        stress_label: res.stress_label,
        confidence_note: res.confidence_note,
        isDemo: false,
      });
      setRawResponse(res);
      setAnalysisState('done');
    } catch (err) {
      const msg =
        err instanceof TypeError
          ? 'Analysis service unavailable — Demo Mode is active.'
          : err instanceof Error
            ? err.message
            : 'Unable to analyze this clip. Please try again.';
      setErrorMsg(msg);
      setAnalysisState('error');
      setResult(DEMO_ANALYSIS);
    }
  }, [selectedFile, audioSrc, audioFilename, selectedDriverCode]);

  const analyzing = analysisState === 'analyzing';

  return (
    <div className="min-h-screen">
      <Header status={backendStatus} />

      <main className="mx-auto max-w-6xl px-4 py-5 sm:px-6 sm:py-6">
        {/* Demo / live status banner */}
        {(backendStatus === 'disconnected' || isDemo) && (
          <div className="mb-4 flex items-center gap-2 rounded-md border border-amber-500/30 bg-amber-500/5 px-3 py-2">
            <Sparkles className="h-3.5 w-3.5 shrink-0 text-amber-400" />
            <span className="font-mono text-[10px] tracking-[0.18em] text-amber-400">DEMO MODE</span>
            <span className="text-xs text-carbon-300">
              {backendStatus === 'disconnected'
                ? 'Backend unavailable — showing illustrative sample data.'
                : 'Showing illustrative sample data — not from live backend.'}
            </span>
          </div>
        )}

        {/* DRIVER — compact full width */}
        <SectionCard title="DRIVER" icon={<User className="h-4 w-4" />}>
          <DriverCard driver={DEMO_DRIVER} />
        </SectionCard>

        {/* Two-column: RADIO AUDIO | DETECTED MOOD */}
        <div className="mt-4 grid grid-cols-1 items-start gap-4 lg:grid-cols-2">
          <SectionCard
            title="RADIO AUDIO"
            icon={<RadioIcon className="h-4 w-4" />}
            badge={
              <span className="font-mono text-[10px] tracking-[0.16em] text-carbon-500">
                UPLOAD / ANALYZE
              </span>
            }
          >
            <div className="space-y-3">
              <AudioPlayer src={audioSrc} filename={audioFilename} />
              <UploadAudio
                onFileSelect={handleFileSelect}
                selectedFile={selectedFile}
                onAnalyze={handleAnalyze}
                analysisState={analysisState}
                disabled={backendStatus === 'disconnected'}
                hasAudioSrc={Boolean(audioSrc)}
              />
              {backendStatus === 'disconnected' && (
                <p className="font-mono text-[10px] leading-relaxed tracking-wide text-carbon-500">
                  Backend offline — analysis disabled. Demo Mode is active.
                </p>
              )}
              <AnalyzingOverlay visible={analyzing} />
              {errorMsg && (
                <div className="flex items-start gap-2 rounded-md border border-racing-500/40 bg-racing-500/5 px-3 py-2.5">
                  <AlertTriangle className="h-4 w-4 shrink-0 text-racing-400" />
                  <span className="text-sm text-racing-300">{errorMsg}</span>
                </div>
              )}
            </div>
          </SectionCard>

          <SectionCard title="DETECTED MOOD" icon={<HeartPulse className="h-4 w-4" />}>
            <MoodCard stressLabel={result.stress_label} />
          </SectionCard>
        </div>

        {/* TRANSCRIPT — full width */}
        <div className="mt-4">
          <SectionCard title="DRIVER RADIO TRANSCRIPT" icon={<FileText className="h-4 w-4" />}>
            <TranscriptCard
              transcript={result.transcript}
              confidenceNote={result.confidence_note}
              driverCode={DEMO_DRIVER.code}
              clipId={result.clip_id}
            />
          </SectionCard>
        </div>

        {/* Two-column: EMOTION METRICS | LAP TIMES */}
        <div className="mt-4 grid grid-cols-1 items-start gap-4 lg:grid-cols-2">
          <SectionCard title="EMOTION METRICS" icon={<Gauge className="h-4 w-4" />}>
            <EmotionMetrics
              arousal={result.arousal}
              valence={result.valence}
              dominance={result.dominance}
            />
          </SectionCard>

          <SectionCard
            title="LAP TIMES"
            icon={<Timer className="h-4 w-4" />}
            badge={
              <div className="flex items-center gap-2">
                <select
                  value={selectedDriverCode}
                  onChange={(e) => setSelectedDriverCode(e.target.value)}
                  aria-label="Select driver for lap times"
                  className="rounded border border-carbon-600 bg-carbon-800 px-1.5 py-0.5 font-mono text-[10px] tracking-wider text-carbon-200 outline-none transition hover:border-carbon-500 focus:border-racing-500"
                >
                  {AVAILABLE_DRIVERS.map((d) => (
                    <option key={d.code} value={d.code}>
                      {d.code}
                    </option>
                  ))}
                </select>
                <span className="rounded border border-carbon-600 px-1.5 py-0.5 font-mono text-[9px] tracking-[0.16em] text-carbon-400">
                  {selectedDriverCode} • {lapSourceLabel}
                </span>
              </div>
            }
          >
            <LapTimeChart data={lapData} />
          </SectionCard>
        </div>

        {/* ADVANCED / DEVELOPER */}
        <div className="mt-4">
          <AdvancedPanel rawResponse={rawResponse} backendStatus={backendStatus} />
        </div>

        <footer className="mt-6 border-t border-carbon-800 pt-4 text-center">
          <p className="font-mono text-[10px] tracking-[0.16em] text-carbon-600">
            SILENT CO-DRIVER · F1 DRIVER RADIO MOOD ANALYSIS
          </p>
        </footer>
      </main>
    </div>
  );
}

export default App;
