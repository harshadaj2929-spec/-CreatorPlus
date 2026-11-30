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

async function request(endpoint, options = {}) {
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
      throw new Error(errBody.detail || `Server returned ${res.status}: ${res.statusText}`);
    }
    return await res.json();
  } catch (err) {
    // Render free tier sleeps after inactivity — retry once on network
    // failure with a longer wait so the first request can wake the server.
    if (err instanceof TypeError && !options._retried) {
      await new Promise((r) => setTimeout(r, 4000));
      return request(endpoint, { ...options, _retried: true });
    }
    if (err instanceof TypeError) {
      throw new Error(
        'Cannot reach the server — it may be waking up (free hosting sleeps when idle). Please retry in ~30 seconds.'
      );
    }
    console.error(`API Error on [${options.method || 'GET'} ${url}]:`, err);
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
