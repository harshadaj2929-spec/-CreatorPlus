/**
 * CreatorPulse AI — Centralized Frontend API Client (v2)
 * --------------------------------------------------------
 * All backend communications pass through these typed wrapper functions.
 * Fallbacks and friendly error objects prevent silent UI failures.
 *
 * New in v2: agent streaming (SSE), image gen, brand profile, projects.
 * Removed in v2: prediction, ML lab (prediction service gone).
 */

const BASE_URL = import.meta.env.VITE_API_URL || '';

const SAFE_METHODS = new Set(['GET', 'HEAD']);
const RETRYABLE_STATUS = new Set([502, 503, 504]);
// Render free instances can take ~30-60s to wake. These waits cover that window.
const RETRY_DELAYS_MS = [4000, 8000, 15000, 30000, 45000];

function sleep(ms) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

function methodOf(options) {
  return (options.method || 'GET').toUpperCase();
}

function isRetryableStatus(status, options) {
  return RETRYABLE_STATUS.has(status) && SAFE_METHODS.has(methodOf(options));
}

export function getErrorMessage(value) {
  if (value == null || value === '') return '';
  if (typeof value === 'string') return value;
  if (Array.isArray(value)) {
    return value.map(getErrorMessage).filter(Boolean).join('; ');
  }
  if (typeof value === 'object') {
    if (value instanceof Error) return value.message || '';
    const nested = value.message || value.msg || value.error || value.detail;
    if (nested && nested !== value) return getErrorMessage(nested);
    try {
      return JSON.stringify(value);
    } catch {
      return String(value);
    }
  }
  return String(value);
}

async function request(endpoint, options = {}, attempt = 0) {
  const url = `${BASE_URL}${endpoint}`;
  const config = {
    headers: {
      'Content-Type': 'application/json',
      ...options.headers,
    },
    ...options,
  };

  try {
    const res = await fetch(url, config);
    if (!res.ok) {
      const errBody = await res.json().catch(() => ({}));
      const message = getErrorMessage(errBody.detail) || `Server returned ${res.status}: ${res.statusText}`;

      if (isRetryableStatus(res.status, options) && attempt < RETRY_DELAYS_MS.length) {
        await sleep(RETRY_DELAYS_MS[attempt]);
        return request(endpoint, options, attempt + 1);
      }

      throw new Error(message);
    }
    return await res.json();
  } catch (err) {
    const isNetworkError = err instanceof TypeError;
    const method = methodOf(options);
    const canRetryNetwork = isNetworkError && (SAFE_METHODS.has(method) || attempt === 0);
    const canRetry = attempt < RETRY_DELAYS_MS.length && canRetryNetwork;

    if (canRetry) {
      await sleep(RETRY_DELAYS_MS[attempt]);
      return request(endpoint, options, attempt + 1);
    }

    if (isNetworkError) {
      throw new Error(
        'Cannot reach the server — it may be waking up (free hosting sleeps when idle). Please retry in ~30 seconds.'
      );
    }
    console.error(`API Error on [${methodOf(options)} ${url}]:`, err);
    throw err;
  }
}

// ----------------- Health -----------------
export const getHealth = () => request('/api/health');

// ----------------- Dashboard -----------------
export const getDashboardSummary = (platform = 'all') =>
  request(`/api/dashboard/summary?platform=${platform}`);

export const getSnapshots = (platform = 'all', days = 30) =>
  request(`/api/dashboard/snapshots?platform=${platform}&days=${days}`);

export const getRecentPosts = (platform = 'all', postType = 'all', limit = 20) =>
  request(`/api/dashboard/posts?platform=${platform}&post_type=${postType}&limit=${limit}`);

export const getTopPosts = (platform = 'all', limit = 5) =>
  request(`/api/dashboard/top-posts?platform=${platform}&limit=${limit}`);

export const getBottomPosts = (platform = 'all', limit = 5) =>
  request(`/api/dashboard/bottom-posts?platform=${platform}&limit=${limit}`);

export const getCreators = (platform = 'all') =>
  request(`/api/dashboard/creators?platform=${platform}`);

// ----------------- Trends -----------------
export const getTrends = (platform = 'all', timeWindow = 'all') =>
  request(`/api/trends?platform=${platform}&time_window=${timeWindow}`);

// ----------------- Content (legacy template, demo mode) -----------------
export const generateContent = (payload) =>
  request('/api/content/generate', {
    method: 'POST',
    body: JSON.stringify(payload),
  });

// ----------------- Drafts / Content Library -----------------
export const getDrafts = (platform = 'all', status = 'all') =>
  request(`/api/drafts?platform=${platform}&status=${status}`);

export const createDraft = (draft) =>
  request('/api/drafts', {
    method: 'POST',
    body: JSON.stringify(draft),
  });

export const updateDraft = (draftId, updates) =>
  request(`/api/drafts/${draftId}`, {
    method: 'PUT',
    body: JSON.stringify(updates),
  });

export const deleteDraft = (draftId) =>
  request(`/api/drafts/${draftId}`, {
    method: 'DELETE',
  });

// ----------------- Images (thumbnails & platform creatives) -----------------
export const getImageConfig = () => request('/api/images/config');

export const generateThumbnail = (payload) =>
  request('/api/images/thumbnail', {
    method: 'POST',
    body: JSON.stringify(payload),
  });

export const generatePlatformImage = (payload) =>
  request('/api/images/generate', {
    method: 'POST',
    body: JSON.stringify(payload),
  });

// ----------------- AI Thumbnail Generator -----------------
export const getThumbnailConfig = () => request('/api/thumbnails/config');

export const generateYouTubeThumbnail = (payload) =>
  request('/api/thumbnails/generate', {
    method: 'POST',
    body: JSON.stringify(payload),
  });

export const updateThumbnailHeadline = (payload) =>
  request('/api/thumbnails/text', {
    method: 'POST',
    body: JSON.stringify(payload),
  });

// ----------------- Creator Toolkit -----------------
export const runToolkitTool = (tool, payload) =>
  request(`/api/toolkit/${tool}`, {
    method: 'POST',
    body: JSON.stringify(payload),
  });

// ----------------- Comments -----------------
export const getComments = (platform = 'all', sentiment = 'all', theme = 'all', isQuestion = null) => {
  let query = `/api/comments?platform=${platform}&sentiment=${sentiment}&theme=${theme}`;
  if (isQuestion !== null) query += `&is_question=${isQuestion}`;
  return request(query);
};

export const getCommentsSummary = (platform = 'all') =>
  request(`/api/comments/summary?platform=${platform}`);

// ----------------- Settings & Integrations -----------------
export const getIntegrations = () => request('/api/settings/integrations');
