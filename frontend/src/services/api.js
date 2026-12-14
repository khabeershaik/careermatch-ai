/**
 * Frontend API client for CareerMatch AI.
 * Reads the backend URL from VITE_API_BASE_URL (never store secret keys here).
 */

const RAW_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api';

export const API_BASE_URL = RAW_BASE_URL.replace(/\/+$/, '');

async function postFormData(endpoint, { resumeFile, jobDescription, jobRole }) {
  const formData = new FormData();
  formData.append('resume', resumeFile);
  formData.append('job_description', jobDescription);
  if (jobRole && jobRole.trim()) {
    formData.append('job_role', jobRole.trim());
  }

  let response;
  try {
    response = await fetch(`${API_BASE_URL}${endpoint}`, {
      method: 'POST',
      body: formData,
    });
  } catch {
    throw new Error(
      `Network error: could not connect to the backend at ${API_BASE_URL}. Please ensure the FastAPI server is running on port 8000.`
    );
  }

  let payload = null;
  try {
    payload = await response.json();
  } catch {
    payload = null;
  }

  if (!response.ok) {
    if (response.status === 429) {
      throw new Error(
        payload?.detail ||
          'Gemini API rate limit exceeded. Please wait a moment and try again.'
      );
    }

    const detail =
      payload?.detail ||
      `Request failed with status ${response.status}. Please check your inputs and try again.`;
    throw new Error(detail);
  }

  return payload;
}

/**
 * Checks whether the FastAPI backend is reachable.
 */
export async function checkBackendHealth() {
  const response = await fetch(`${API_BASE_URL}/health`);
  if (!response.ok) {
    throw new Error(`Health check failed with status ${response.status}.`);
  }
  return response.json();
}

/**
 * Phase 2 endpoint: validates inputs and extracts PDF resume text.
 */
export async function previewResumeAnalysis({ resumeFile, jobDescription, jobRole }) {
  return postFormData('/analyze/preview', {
    resumeFile,
    jobDescription,
    jobRole,
  });
}

/**
 * Phase 3 endpoint: extracts PDF text and runs Gemini AI analysis + backend scoring.
 */
export async function analyzeResume({ resumeFile, jobDescription, jobRole }) {
  return postFormData('/analyze', {
    resumeFile,
    jobDescription,
    jobRole,
  });
}
