import { supabase } from '../lib/supabase.js';

/**
 * Frontend API client for CareerMatch AI.
 * Reads the backend URL from VITE_API_BASE_URL (never store secret keys here)
 * and attaches the current Supabase session access token on protected requests.
 */

const RAW_BASE_URL =
  import.meta.env?.VITE_API_BASE_URL || 'http://localhost:8000/api';

export function normalizeApiBaseUrl(rawUrl) {
  const cleaned = String(rawUrl || 'http://localhost:8000/api')
    .trim()
    .replace(/\/+$/, '');
  return cleaned.endsWith('/api') ? cleaned : `${cleaned}/api`;
}

export const API_BASE_URL = normalizeApiBaseUrl(RAW_BASE_URL);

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

async function getValidAccessToken(authClient) {
  if (!authClient) {
    throw new Error(
      'Supabase authentication is not configured. Please set VITE_SUPABASE_URL and VITE_SUPABASE_ANON_KEY.'
    );
  }

  const { data, error } = await authClient.auth.getSession();
  if (error) {
    throw new Error('Unable to read your login session. Please log in again.');
  }

  let session = data?.session ?? null;
  if (!session) {
    throw new Error('You must be logged in to perform this action.');
  }

  const nowSeconds = Math.floor(Date.now() / 1000);
  const isExpiringSoon =
    typeof session.expires_at === 'number' && session.expires_at <= nowSeconds + 15;

  if (isExpiringSoon || !session.access_token) {
    const { data: refreshed, error: refreshError } =
      await authClient.auth.refreshSession();
    if (refreshError || !refreshed?.session?.access_token) {
      await authClient.auth.signOut().catch(() => {});
      throw new Error('Your session has expired. Please log in again.');
    }
    session = refreshed.session;
  }

  return session.access_token;
}

async function fetchWithHeaders(endpoint, options, token) {
  const headers = new Headers(options.headers || {});
  if (token) {
    headers.set('Authorization', `Bearer ${token}`);
  }

  try {
    return await fetch(`${API_BASE_URL}${endpoint}`, {
      ...options,
      headers,
    });
  } catch {
    throw new Error(
      'Network error: could not reach the server. Please check your connection and try again.'
    );
  }
}

export async function requestJson(
  endpoint,
  options = {},
  { requiresAuth = true, authClient = supabase } = {}
) {
  let token = null;
  if (requiresAuth) {
    token = await getValidAccessToken(authClient);
  }

  let response = await fetchWithHeaders(endpoint, options, token);

  // If the server returns 401, attempt one session refresh before signing out
  if (response.status === 401 && requiresAuth && authClient) {
    const { data: refreshed, error: refreshError } =
      await authClient.auth.refreshSession();
    const freshToken = refreshed?.session?.access_token;

    if (!refreshError && freshToken) {
      response = await fetchWithHeaders(endpoint, options, freshToken);
    }

    if (response.status === 401) {
      await authClient.auth.signOut().catch(() => {});
      const detail = await parseErrorDetail(
        response,
        'Your session has expired or is invalid. Please log in again.'
      );
      throw new Error(detail);
    }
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

async function postFormData(
  endpoint,
  { resumeFile, jobDescription, jobRole },
  requestConfig
) {
  const formData = new FormData();
  formData.append('resume', resumeFile);
  formData.append('job_description', jobDescription);
  if (jobRole && jobRole.trim()) {
    formData.append('job_role', jobRole.trim());
  }

  return requestJson(
    endpoint,
    {
      method: 'POST',
      body: formData,
    },
    requestConfig
  );
}

/**
 * Public health check endpoint.
 */
export async function checkBackendHealth() {
  return requestJson('/health', {}, { requiresAuth: false });
}

/**
 * Phase 2 endpoint (protected): validates inputs and extracts PDF resume text.
 */
export async function previewResumeAnalysis(
  { resumeFile, jobDescription, jobRole },
  requestConfig
) {
  return postFormData(
    '/analyze/preview',
    { resumeFile, jobDescription, jobRole },
    requestConfig
  );
}

/**
 * Phase 3-5 endpoint (protected): extracts PDF text, runs Gemini AI analysis, scores, and saves for user.
 */
export async function analyzeResume(
  { resumeFile, jobDescription, jobRole },
  requestConfig
) {
  return postFormData(
    '/analyze',
    { resumeFile, jobDescription, jobRole },
    requestConfig
  );
}

/**
 * Phase 4-5 endpoint (protected): fetch saved analyses belonging to the current user.
 */
export async function fetchAnalysisHistory(requestConfig) {
  return requestJson('/history', {}, requestConfig);
}

/**
 * Phase 4-5 endpoint (protected): fetch one saved analysis report owned by the current user.
 */
export async function fetchAnalysisById(analysisId, requestConfig) {
  return requestJson(
    `/history/${encodeURIComponent(analysisId)}`,
    {},
    requestConfig
  );
}

/**
 * Phase 4-5 endpoint (protected): delete one saved analysis owned by the current user.
 */
export async function deleteAnalysisById(analysisId, requestConfig) {
  return requestJson(
    `/history/${encodeURIComponent(analysisId)}`,
    { method: 'DELETE' },
    requestConfig
  );
}
