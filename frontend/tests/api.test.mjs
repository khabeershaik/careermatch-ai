import test from 'node:test';
import assert from 'node:assert/strict';

import {
  analyzeResume,
  checkBackendHealth,
  deleteAnalysisById,
  fetchAnalysisById,
  fetchAnalysisHistory,
  normalizeApiBaseUrl,
  requestJson,
} from '../src/services/api.js';

function makeAuthClient({
  token = 'test-access-token',
  expiresAt = Math.floor(Date.now() / 1000) + 3600,
  refreshedToken = 'refreshed-access-token',
  refreshShouldFail = false,
} = {}) {
  let signOutCount = 0;
  let refreshCount = 0;

  return {
    get signOutCount() {
      return signOutCount;
    },
    get refreshCount() {
      return refreshCount;
    },
    auth: {
      async getSession() {
        if (!token) {
          return { data: { session: null }, error: null };
        }
        return {
          data: {
            session: {
              access_token: token,
              expires_at: expiresAt,
            },
          },
          error: null,
        };
      },
      async refreshSession() {
        refreshCount += 1;
        if (refreshShouldFail || !refreshedToken) {
          return { data: { session: null }, error: new Error('Refresh failed') };
        }
        return {
          data: {
            session: {
              access_token: refreshedToken,
              expires_at: Math.floor(Date.now() / 1000) + 3600,
            },
          },
          error: null,
        };
      },
      async signOut() {
        signOutCount += 1;
        return { error: null };
      },
    },
  };
}

function makeJsonResponse(status, body) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { 'Content-Type': 'application/json' },
  });
}

test('attaches Bearer token on protected endpoints', async () => {
  const originalFetch = globalThis.fetch;
  const calls = [];
  globalThis.fetch = async (url, options) => {
    calls.push({ url, options });
    return makeJsonResponse(200, { items: [], total: 0 });
  };

  try {
    const authClient = makeAuthClient({ token: 'user-jwt-123' });
    await fetchAnalysisHistory({ authClient });
    await fetchAnalysisById('abc-123', { authClient });
    await deleteAnalysisById('abc-123', { authClient });

    const fakePdf = new Blob(['%PDF-1.4'], { type: 'application/pdf' });
    await analyzeResume(
      { resumeFile: fakePdf, jobDescription: 'x'.repeat(60), jobRole: 'Engineer' },
      { authClient }
    );

    assert.equal(calls.length, 4);
    for (const call of calls) {
      const authHeader = call.options.headers.get('Authorization');
      assert.equal(authHeader, 'Bearer user-jwt-123');
    }
  } finally {
    globalThis.fetch = originalFetch;
  }
});

test('public health endpoint does not require auth token', async () => {
  const originalFetch = globalThis.fetch;
  let capturedOptions = null;
  globalThis.fetch = async (_url, options) => {
    capturedOptions = options;
    return makeJsonResponse(200, { status: 'healthy' });
  };

  try {
    const result = await checkBackendHealth();
    assert.equal(result.status, 'healthy');
    assert.equal(capturedOptions.headers.get('Authorization'), null);
  } finally {
    globalThis.fetch = originalFetch;
  }
});

test('missing session throws clear error without calling fetch', async () => {
  const originalFetch = globalThis.fetch;
  let fetchCalled = false;
  globalThis.fetch = async () => {
    fetchCalled = true;
    return makeJsonResponse(200, {});
  };

  try {
    const authClient = makeAuthClient({ token: null });
    await assert.rejects(
      () => fetchAnalysisHistory({ authClient }),
      /must be logged in/i
    );
    assert.equal(fetchCalled, false);
  } finally {
    globalThis.fetch = originalFetch;
  }
});

test('refreshes expiring session proactively before request', async () => {
  const originalFetch = globalThis.fetch;
  let sentToken = null;
  globalThis.fetch = async (_url, options) => {
    sentToken = options.headers.get('Authorization');
    return makeJsonResponse(200, { items: [], total: 0 });
  };

  try {
    const authClient = makeAuthClient({
      token: 'about-to-expire',
      expiresAt: Math.floor(Date.now() / 1000) + 5,
      refreshedToken: 'fresh-jwt-456',
    });

    await fetchAnalysisHistory({ authClient });
    assert.equal(authClient.refreshCount, 1);
    assert.equal(sentToken, 'Bearer fresh-jwt-456');
  } finally {
    globalThis.fetch = originalFetch;
  }
});

test('handles HTTP 401 by refreshing once and signing out cleanly on repeated 401', async () => {
  const originalFetch = globalThis.fetch;
  let fetchCount = 0;
  globalThis.fetch = async () => {
    fetchCount += 1;
    return makeJsonResponse(401, { detail: 'Authentication token has expired.' });
  };

  try {
    const authClient = makeAuthClient({
      token: 'stale-jwt',
      refreshedToken: 'still-rejected-jwt',
    });

    await assert.rejects(
      () => requestJson('/history', {}, { authClient }),
      /expired/i
    );
    assert.equal(authClient.refreshCount, 1);
    assert.equal(fetchCount, 2);
    assert.equal(authClient.signOutCount, 1);
  } finally {
    globalThis.fetch = originalFetch;
  }
});

test('preserves 429 rate limit detail without signing out', async () => {
  const originalFetch = globalThis.fetch;
  globalThis.fetch = async () =>
    makeJsonResponse(429, { detail: 'Gemini API rate limit exceeded.' });

  try {
    const authClient = makeAuthClient();
    await assert.rejects(
      () => requestJson('/analyze', { method: 'POST' }, { authClient }),
      /rate limit exceeded/i
    );
    assert.equal(authClient.signOutCount, 0);
  } finally {
    globalThis.fetch = originalFetch;
  }
});

test('normalizeApiBaseUrl ensures /api prefix is always present', () => {
  assert.equal(
    normalizeApiBaseUrl('https://api.example.com'),
    'https://api.example.com/api'
  );
  assert.equal(
    normalizeApiBaseUrl('https://api.example.com/'),
    'https://api.example.com/api'
  );
  assert.equal(
    normalizeApiBaseUrl('https://api.example.com/api'),
    'https://api.example.com/api'
  );
  assert.equal(
    normalizeApiBaseUrl('  https://api.example.com/api/  '),
    'https://api.example.com/api'
  );
});
