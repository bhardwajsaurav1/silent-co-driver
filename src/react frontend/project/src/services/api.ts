import type { AnalyzeResponse, HealthResponse } from '@/types/api';

const API_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

/**
 * Check backend health via GET /health.
 * Returns true if the backend reports healthy, false otherwise.
 */
export async function checkHealth(): Promise<boolean> {
  try {
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 4000);
    const res = await fetch(`${API_URL}/health`, {
      method: 'GET',
      signal: controller.signal,
    });
    clearTimeout(timeout);
    if (!res.ok) return false;
    const data = (await res.json()) as HealthResponse;
    return data.status === 'ok' || data.status === 'healthy' || res.ok;
  } catch {
    return false;
  }
}

/**
 * Analyze driver radio audio via POST /analyze (multipart/form-data).
 *
 * Backend form fields (from test_kaggle_api.py):
 *   - audio_file: the audio file (wav/mp3)
 *   - clip_id:   clip identifier
 *   - driver:    driver name
 */
export async function analyzeAudio(
  file: File,
  clipId: string,
  driver: string,
): Promise<AnalyzeResponse> {
  const form = new FormData();
  form.append('audio_file', file);
  form.append('clip_id', clipId);
  form.append('driver', driver);

  const res = await fetch(`${API_URL}/analyze`, {
    method: 'POST',
    body: form,
  });

  if (!res.ok) {
    if (res.status === 422) {
      throw new Error('Please upload a valid audio file.');
    }
    throw new Error('Unable to analyze this audio. Please try again.');
  }

  return (await res.json()) as AnalyzeResponse;
}

export { API_URL };
