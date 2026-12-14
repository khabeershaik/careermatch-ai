/**
 * Frontend API client for CareerMatch AI.
 * Reads the backend URL from VITE_API_BASE_URL (never store secret keys here).
 */

const RAW_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api';

export const API_BASE_URL = RAW_BASE_URL.replace(/\/+$/, '');

async function parseErrorDetail(response, fallback) {
  let payload = null;
  try {
    payload = await response.json();
  } catch {
    payload = null;
  }

  if (response.status === 429) {
    return (
      payload?.detail ||
      'Gemini API rate limit exceeded. Please wait a moment and try again.'
    );
  }

  return payload?.detail || fallback;
}

async function requestJson(endpoint, options = {}) {
  let response;
  try {
    response = await fetch(`${API_BASE_URL}${endpoint}`, options);
  } catch {
    throw new Error(
      `Network error: could not connect to the backend at ${API_BASE_URL}. Please ensure the FastAPI server is running on port 8000.`
    );
  }

  if (!response.ok) {
    const detail = await parseErrorDetail(
      response,
      `Request failed with status ${response.status}.`
    );
    throw new Error(detail);
  }

  return response.json();
}

async function postFormData(endpoint, { resumeFile, jobDescription, jobRole }) {
  const formData = new FormData();
  formData.append('resume', resumeFile);
  formData.append('job_description', jobDescription);
  if (jobRole && jobRole.trim()) {
    formData.append('job_role', jobRole.trim());
  }

  return requestJson(endpoint, {
    method: 'POST',
    body: formData,
  });
}

/**
 * Checks whether the FastAPI backend is reachable.
 */
export async function checkBackendHealth() {
  return requestJson('/health');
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
 * Phase 3 & 4 endpoint: extracts PDF text, runs Gemini AI analysis, scores, and saves to DB.
 */
export async function analyzeResume({ resumeFile, jobDescription, jobRole }) {
  return postFormData('/analyze', {
    resumeFile,
    jobDescription,
    jobRole,
  });
}

/**
 * Phase 4 endpoint: fetch all saved analyses ordered newest first.
 */
export async function fetchAnalysisHistory() {
  return requestJson('/history');
}

/**
 * Phase 4 endpoint: fetch one full saved analysis report by ID.
 */
export async function fetchAnalysisById(analysisId) {
  return requestJson(`/history/${encodeURIComponent(analysisId)}`);
}

/**
 * Phase 4 endpoint: delete one saved analysis by ID.
 */
export async function deleteAnalysisById(analysisId) {
  return requestJson(`/history/${encodeURIComponent(analysisId)}`, {
    method: 'DELETE',
  });
}
