import test from 'node:test';
import assert from 'node:assert/strict';

import {
  clearDeletedAnalysis,
  createScopedAnalysis,
  getScopedAnalysis,
} from '../src/utils/latestAnalysis.js';

const ANALYSIS_A = {
  id: 'analysis-a-1',
  job_role: 'Backend Engineer',
  compatibility: { score: 82 },
};

const ANALYSIS_B = {
  id: 'analysis-b-1',
  job_role: 'Frontend Engineer',
  compatibility: { score: 74 },
};

test('returns latest analysis only for the matching authenticated user', () => {
  const scoped = createScopedAnalysis('user-a', ANALYSIS_A);

  assert.deepEqual(getScopedAnalysis(scoped, 'user-a'), ANALYSIS_A);
  assert.equal(getScopedAnalysis(scoped, 'user-b'), null);
  assert.equal(getScopedAnalysis(scoped, null), null);
  assert.equal(getScopedAnalysis(scoped, undefined), null);
});

test('does not store analysis without an authenticated user or analysis payload', () => {
  assert.equal(createScopedAnalysis(null, ANALYSIS_A), null);
  assert.equal(createScopedAnalysis('', ANALYSIS_A), null);
  assert.equal(createScopedAnalysis('user-a', null), null);
});

test('prevents User B from seeing User A analysis after logout and switch', () => {
  // User A completes an analysis
  let scopedState = createScopedAnalysis('user-a', ANALYSIS_A);
  assert.deepEqual(getScopedAnalysis(scopedState, 'user-a'), ANALYSIS_A);

  // User A logs out -> currentUserId becomes null
  assert.equal(getScopedAnalysis(scopedState, null), null);

  // User B logs in within the same tab before or after state cleanup
  assert.equal(getScopedAnalysis(scopedState, 'user-b'), null);

  // User B creates their own analysis
  scopedState = createScopedAnalysis('user-b', ANALYSIS_B);
  assert.deepEqual(getScopedAnalysis(scopedState, 'user-b'), ANALYSIS_B);
  assert.equal(getScopedAnalysis(scopedState, 'user-a'), null);
});

test('clears scoped latest analysis when the deleted record matches', () => {
  const scoped = createScopedAnalysis('user-a', ANALYSIS_A);

  // Deleting an unrelated report keeps the current latest analysis intact
  assert.equal(clearDeletedAnalysis(scoped, 'other-id'), scoped);

  // Deleting the currently displayed latest analysis clears it
  assert.equal(clearDeletedAnalysis(scoped, 'analysis-a-1'), null);

  // Deleting when state is already empty stays null
  assert.equal(clearDeletedAnalysis(null, 'analysis-a-1'), null);
});
