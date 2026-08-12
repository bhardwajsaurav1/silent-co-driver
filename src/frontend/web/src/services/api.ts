import type { AnalyzeResponse } from '@/types/api';

const DEFAULT_BACKEND_URL = 'http://localhost:8001';

export const API_URL =
  (import.meta.env.VITE_BACKEND_URL as string | undefined)?.replace(/\/$/, '') ||
  DEFAULT_BACKEND_URL;

/**
 * Check whether the local server proxy is reachable and connected to HF Space.
 */
export async function checkHealth(): Promise<boolean> {
  try {
    const response = await fetch(`${API_URL}/health`, {
      headers: {
        'ngrok-skip-browser-warning': 'true',
      },
    });

    if (!response.ok) return false;
    const data = await response.json();
    return Boolean(data && data.status === 'ok');
  } catch (error) {
    console.error('Local proxy connection failed:', error);
    return false;
  }
}

/**
 * Send radio audio to the local server proxy for analysis.
 */
export async function analyzeAudio(
  file: File,
  clipId: string,
  driver: string,
): Promise<AnalyzeResponse> {
  try {
    const formData = new FormData();
    formData.append('audio_file', file);
    formData.append('clip_id', clipId);
    formData.append('driver', driver);

    const response = await fetch(`${API_URL}/analyze`, {
      method: 'POST',
      headers: {
        'ngrok-skip-browser-warning': 'true',
      },
      body: formData,
    });

    if (!response.ok) {
      const errText = await response.text().catch(() => '');
      throw new Error(
        `Server returned status ${response.status}: ${errText || response.statusText}`,
      );
    }

    const data = await response.json();

    if (!data || typeof data !== 'object') {
      throw new Error('Invalid analysis response from backend proxy.');
    }

    return data as AnalyzeResponse;
  } catch (error) {
    console.error('Audio analysis error:', error);
    if (error instanceof Error) {
      throw error;
    }
    throw new Error('Unable to analyze this audio. Please check local server proxy.');
  }
}