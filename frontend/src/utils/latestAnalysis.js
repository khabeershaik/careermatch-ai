/**
 * Helpers for scoping in-memory latestAnalysis state to a single authenticated
 * user so stale reports cannot leak across logout, user switches, or deletions.
 */

export function createScopedAnalysis(userId, analysis) {
  if (!userId || !analysis) {
    return null;
  }
  return { userId, analysis };
}

export function getScopedAnalysis(scopedEntry, currentUserId) {
  if (!scopedEntry || !currentUserId || scopedEntry.userId !== currentUserId) {
    return null;
  }
  return scopedEntry.analysis ?? null;
}

export function clearDeletedAnalysis(scopedEntry, deletedId) {
  if (!scopedEntry?.analysis) {
    return null;
  }
  if (deletedId && scopedEntry.analysis.id === deletedId) {
    return null;
  }
  return scopedEntry;
}
