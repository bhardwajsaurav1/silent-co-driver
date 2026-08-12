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
  CheckCircle2,
} from 'lucide-react';
import Header from '@/components/Header';
import SectionCard from '@/components/SectionCard';
import DriverCard from '@/components/DriverCard';
import AudioPlayer from '@/components/AudioPlayer';
import UploadAudio from '@/components/UploadAudio';
import MikCilSelector from '@/components/MikCilSelector';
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
  MIKCIL_DATASET_CLIPS,
  type MikCilClip,
  type LapDataPoint,
} from '@/data/demoData';

function getLapNumber(filename: string): number | null {
  const match = filename.match(/lap[-_ ]?(\d+)/i);
  return match ? Number(match[1]) : null;
}

function detectDriverFromFilename(filename: string): DriverInfo | null {
  if (!filename) return null;
  const lower = filename.toLowerCase();
  for (const driver of AVAILABLE_DRIVERS) {
    const lastName = driver.name.toLowerCase().split(' ').pop() || '';
    if (lower.includes(driver.code.toLowerCase()) || (lastName && lower.includes(lastName))) {
      return driver;
    }
  }
  return null;
}

function App() {
  const [backendStatus, setBackendStatus] = useState<BackendStatus>('checking');
  const [inputMode, setInputMode] = useState<'upload' | 'mikcil'>('upload');
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [selectedMikCilClip, setSelectedMikCilClip] = useState<MikCilClip>(MIKCIL_DATASET_CLIPS[0]);
  const [audioSrc, setAudioSrc] = useState<string | null>(null);
  const [audioFilename, setAudioFilename] = useState<string>('');
  const [analysisState, setAnalysisState] = useState<AnalysisState>('idle');
  const [result, setResult] = useState<AnalysisResult | null>(null);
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

  const isLiveResult = result ? !result.isDemo : false;

  const activeDriverInfo = useMemo(() => {
    if (inputMode === 'mikcil') {
      return selectedMikCilClip ? selectedMikCilClip.driverInfo : null;
    }
    if (selectedFile) {
      const detected = detectDriverFromFilename(selectedFile.name);
      if (detected) return detected;
      const found = AVAILABLE_DRIVERS.find((d) => d.code === selectedDriverCode);
      return found || DEMO_DRIVER;
    }
    return null;
  }, [inputMode, selectedMikCilClip, selectedFile, selectedDriverCode]);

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
      radioEventLap !== null && result !== null;

    if (!shouldAttachRadioEvent || !result) return base;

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
  }, [lapSeries, radioEventLap, result]);

  const handleModeSwitch = useCallback(
    (mode: 'upload' | 'mikcil') => {
      setInputMode(mode);
      setErrorMsg(null);
      setResult(null);
      if (mode === 'upload') {
        if (selectedFile) {
          setAudioSrc(URL.createObjectURL(selectedFile));
          setAudioFilename(selectedFile.name);
        } else {
          setAudioSrc(null);
          setAudioFilename('');
        }
      } else {
        setAudioSrc(selectedMikCilClip.audioUrl);
        setAudioFilename(selectedMikCilClip.filename);
        setSelectedDriverCode(selectedMikCilClip.driverInfo.code);
      }
    },
    [selectedFile, selectedMikCilClip],
  );

  const handleSelectMikCilClip = useCallback(
    (clip: MikCilClip) => {
      setSelectedMikCilClip(clip);
      setAudioSrc(clip.audioUrl);
      setAudioFilename(clip.filename);
      setSelectedDriverCode(clip.driverInfo.code);
      setErrorMsg(null);
      setResult(null);
    },
    [],
  );

  const handleFileSelect = useCallback((file: File | null) => {
    setSelectedFile(file);
    setErrorMsg(null);
    setResult(null);
    if (file) {
      setAudioSrc(URL.createObjectURL(file));
      setAudioFilename(file.name);
    } else {
      setAudioSrc(null);
      setAudioFilename('');
    }
  }, []);

  const handleAnalyze = useCallback(async () => {
    let fileToAnalyze: File | null = null;
    let clipIdToUse = `clip-${Date.now()}`;
    let driverToUse = selectedDriverCode;

    if (inputMode === 'upload') {
      fileToAnalyze = selectedFile;
      if (!fileToAnalyze) {
        setErrorMsg('Please upload a .wav or .mp3 audio file to analyze.');
        return;
      }
    } else {
      clipIdToUse = selectedMikCilClip.id;
      driverToUse = selectedMikCilClip.driverInfo.name;
      try {
        const fetchRes = await fetch(selectedMikCilClip.audioUrl);
        const blob = await fetchRes.blob();
        fileToAnalyze = new File([blob], selectedMikCilClip.filename, {
          type: blob.type || 'audio/wav',
        });
      } catch {
        setErrorMsg('Unable to fetch dataset audio clip.');
        return;
      }
    }

    setAnalysisState('analyzing');
    setErrorMsg(null);
    try {
      const res = await analyzeAudio(fileToAnalyze, clipIdToUse, driverToUse);
      setResult({
        clip_id: res.clip_id,
        driver: res.driver || driverToUse,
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
          ? 'Analysis service unavailable — showing sample reference result.'
          : err instanceof Error
            ? err.message
            : 'Unable to analyze this clip. Please try again.';
      setErrorMsg(msg);
      setAnalysisState('error');
      if (inputMode === 'mikcil') {
        setResult(selectedMikCilClip.sampleAnalysis);
      } else {
        setResult(DEMO_ANALYSIS);
      }
    }
  }, [inputMode, selectedFile, audioSrc, audioFilename, selectedDriverCode, selectedMikCilClip]);

  const analyzing = analysisState === 'analyzing';

  return (
    <div className="min-h-screen">
      <Header status={backendStatus} />

      <main className="mx-auto max-w-6xl px-4 py-5 sm:px-6 sm:py-6">
        {/* Banner: Live AI Backend Result vs MikCil Demo vs Offline Demo */}
        {isLiveResult ? (
          <div className="mb-4 flex items-center gap-2 rounded-md border border-emerald-500/30 bg-emerald-500/10 px-3 py-2">
            <CheckCircle2 className="h-3.5 w-3.5 shrink-0 text-emerald-400" />
            <span className="font-mono text-[10px] tracking-[0.18em] text-emerald-400">LIVE BACKEND RESULT</span>
            <span className="text-xs text-emerald-200">
              Analysis produced by live AI model via private Hugging Face Space (/analyze_audio_api).
            </span>
          </div>
        ) : inputMode === 'mikcil' ? (
          <div className="mb-4 flex items-center gap-2 rounded-md border border-amber-500/30 bg-amber-500/5 px-3 py-2">
            <Sparkles className="h-3.5 w-3.5 shrink-0 text-amber-400" />
            <span className="font-mono text-[10px] tracking-[0.18em] text-amber-400">MIKCIL DATASET MODE</span>
            <span className="text-xs text-carbon-300">
              Browsing MikCil/f1-team-radio dataset clips. Click ANALYZE RADIO to run live AI backend inference.
            </span>
          </div>
        ) : (
          <div className="mb-4 flex items-center gap-2 rounded-md border border-amber-500/30 bg-amber-500/5 px-3 py-2">
            <Sparkles className="h-3.5 w-3.5 shrink-0 text-amber-400" />
            <span className="font-mono text-[10px] tracking-[0.18em] text-amber-400">DEMO MODE</span>
            <span className="text-xs text-carbon-300">
              {backendStatus === 'disconnected'
                ? 'Backend offline — showing illustrative sample data.'
                : 'Upload audio or select a dataset clip and click ANALYZE RADIO for live inference.'}
            </span>
          </div>
        )}

        {/* DRIVER — compact full width */}
        <SectionCard title="DRIVER" icon={<User className="h-4 w-4" />}>
          <DriverCard driver={activeDriverInfo} />
        </SectionCard>

        {/* Two-column top section: RADIO AUDIO (Left) | DETECTED MOOD + EMOTION METRICS Stack (Right) */}
        <div className="mt-4 grid grid-cols-1 items-start gap-4 lg:grid-cols-2">
          {/* LEFT: RADIO AUDIO Section with Mode Switcher */}
          <SectionCard
            title="RADIO AUDIO"
            icon={<RadioIcon className="h-4 w-4" />}
            badge={
              <div className="flex items-center gap-1 rounded border border-carbon-700 bg-carbon-900/80 p-0.5">
                <button
                  type="button"
                  onClick={() => handleModeSwitch('upload')}
                  className={`rounded px-2.5 py-1 font-mono text-[10px] font-semibold tracking-[0.14em] transition ${
                    inputMode === 'upload'
                      ? 'bg-racing-500 text-white shadow'
                      : 'text-carbon-400 hover:text-carbon-200'
                  }`}
                >
                  UPLOAD AUDIO
                </button>
                <button
                  type="button"
                  onClick={() => handleModeSwitch('mikcil')}
                  className={`rounded px-2.5 py-1 font-mono text-[10px] font-semibold tracking-[0.14em] transition ${
                    inputMode === 'mikcil'
                      ? 'bg-racing-500 text-white shadow'
                      : 'text-carbon-400 hover:text-carbon-200'
                  }`}
                >
                  MIKCIL DATASET
                </button>
              </div>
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
                hideDropzone={inputMode === 'mikcil'}
              >
                {inputMode === 'mikcil' && (
                  <MikCilSelector
                    clips={MIKCIL_DATASET_CLIPS}
                    selectedClip={selectedMikCilClip}
                    onSelectClip={handleSelectMikCilClip}
                    disabled={analyzing}
                  />
                )}
              </UploadAudio>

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

          {/* RIGHT: Stacked DETECTED MOOD + EMOTION METRICS */}
          <div className="space-y-4">
            <SectionCard title="DETECTED MOOD" icon={<HeartPulse className="h-4 w-4" />}>
              <MoodCard stressLabel={result?.stress_label ?? null} />
            </SectionCard>

            <SectionCard title="EMOTION METRICS" icon={<Gauge className="h-4 w-4" />}>
              <EmotionMetrics
                arousal={result?.arousal ?? 0}
                valence={result?.valence ?? 0}
                dominance={result?.dominance ?? 0}
              />
            </SectionCard>
          </div>
        </div>

        {/* DRIVER RADIO TRANSCRIPT — Full Width */}
        <div className="mt-4">
          <SectionCard title="DRIVER RADIO TRANSCRIPT" icon={<FileText className="h-4 w-4" />}>
            <TranscriptCard
              transcript={result?.transcript ?? ''}
              confidenceNote={result?.confidence_note}
              driverCode={activeDriverInfo?.code}
              clipId={result?.clip_id}
            />
          </SectionCard>
        </div>

        {/* WIDE LAP TIMES CHART — Full Width */}
        <div className="mt-4">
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

        {/* ADVANCED / DEVELOPER — Full Width */}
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
