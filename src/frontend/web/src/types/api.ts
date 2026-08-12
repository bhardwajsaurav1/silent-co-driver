// Backend API types — field names match test_kaggle_api.py exactly

export type StressLabel = 'STRESSED' | 'TIRED' | 'CALM';

/** Response from POST /analyze */
export interface AnalyzeResponse {
  clip_id: string;
  driver: string;
  transcript: string;
  arousal: number;
  dominance: number;
  valence: number;
  stress_label: StressLabel;
  confidence_note?: string;
}

/** GET /health response */
export interface HealthResponse {
  status: string;
  [key: string]: unknown;
}

export type BackendStatus =
  | 'connected'
  | 'disconnected'
  | 'checking';

export type AnalysisState =
  | 'idle'
  | 'analyzing'
  | 'done'
  | 'error';

export interface AnalysisResult {
  clip_id: string;
  driver: string;
  transcript: string;
  arousal: number;
  valence: number;
  dominance: number;
  stress_label: StressLabel;
  confidence_note?: string;
  isDemo: boolean;
}