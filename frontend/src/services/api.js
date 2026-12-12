/**
 * Frontend API client for CareerMatch AI.
 * Reads the backend URL from VITE_API_BASE_URL (never store secret keys here).
 */

const RAW_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api';

export const API_BASE_URL = RAW_BASE_URL.replace(/\/+$/, '');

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
 * Submits a PDF resume and job description via FormData to POST /api/analyze/preview.
 * Returns extracted resume text and validated metadata from the backend.
 */
export async function previewResumeAnalysis({ resumeFile, jobDescription, jobRole }) {
  const formData = new FormData();
  formData.append('resume', resumeFile);
  formData.append('job_description', jobDescription);
  if (jobRole && jobRole.trim()) {
    formData.append('job_role', jobRole.trim());
  }

  let response;
  try {
    response = await fetch(`${API_BASE_URL}/analyze/preview`, {
      method: 'POST',
      body: formData,
    });
  } catch {
    throw new Error(
      `Could not connect to the backend at ${API_BASE_URL}. Please ensure the FastAPI server is running on port 8000.`
    );
  }

  let payload = null;
  try {
    payload = await response.json();
  } catch {
    payload = null;
  }

  if (!response.ok) {
    const detail =
      payload?.detail ||
      `Request failed with status ${response.status}. Please check your inputs and try again.`;
    throw new Error(detail);
  }

  return payload;
}
