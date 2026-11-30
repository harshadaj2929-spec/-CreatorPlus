const API_BASE = import.meta.env.VITE_API_URL || '';

/**
 * Resolve a backend media path (e.g. "/api/images/media/x.jpg") to an
 * absolute URL. Absolute URLs pass through unchanged.
 */
export function mediaUrl(url) {
  if (!url) return url;
  if (url.startsWith('http://') || url.startsWith('https://') || url.startsWith('data:')) {
    return url;
  }
  return `${API_BASE}${url}`;
}

/**
 * Download a remote image URL as a file.
 * Tries fetch→blob first (works when the CDN sends CORS headers);
 * falls back to opening the URL in a new tab.
 */
export async function downloadImage(url, filename = 'creatorpulse-image.png') {
  url = mediaUrl(url);
  try {
    const res = await fetch(url);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const blob = await res.blob();
    const objectUrl = URL.createObjectURL(blob);
    const a = document.createElement('a');
    a.href = objectUrl;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(objectUrl);
    return true;
  } catch {
    window.open(url, '_blank', 'noopener');
    return false;
  }
}

/** Slugify text into a safe filename. */
export function slugify(text, fallback = 'image') {
  const slug = (text || '')
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '')
    .slice(0, 48);
  return slug || fallback;
}
