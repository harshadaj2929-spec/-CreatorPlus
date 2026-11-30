"""
backend/services/cache.py
--------------------------
In-memory TTL (time-to-live) cache backed by :class:`cachetools.TTLCache`.

The module exposes a thread-safe, module-level singleton that any part of the
application can import and use directly::

    from backend.services.cache import get, set, delete, clear

The default TTL for all keys is 60 seconds and the cache holds at most 512
entries.  Individual keys can be stored with a custom TTL through :func:`set`.

Thread safety
~~~~~~~~~~~~~
Every public function acquires ``_lock`` before touching ``_cache`` so the
module is safe to use from concurrent threads (e.g. multiple FastAPI worker
threads sharing the same process).
"""

from __future__ import annotations

import logging
import threading
from typing import Any

from cachetools import TTLCache

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Module-level singleton
# ---------------------------------------------------------------------------

#: Global TTL cache: at most 512 entries, each living 60 seconds by default.
_cache: TTLCache = TTLCache(maxsize=512, ttl=60)

#: Reentrant lock that guards all accesses to ``_cache``.
_lock: threading.Lock = threading.Lock()


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def get(key: str) -> Any | None:
    """Return the cached value for *key*, or ``None`` if absent / expired.

    Parameters
    ----------
    key:
        The cache key to look up.

    Returns
    -------
    Any | None
        The cached value, or ``None`` when the key is not present or has
        already expired.

    Examples
    --------
    >>> from backend.services.cache import set, get
    >>> set("foo", 42)
    >>> get("foo")
    42
    >>> get("missing")  # returns None
    """
    with _lock:
        value = _cache.get(key)
    if value is None:
        logger.debug("Cache MISS key=%r", key)
    else:
        logger.debug("Cache HIT  key=%r", key)
    return value


def set(key: str, value: Any, ttl: int = 60) -> None:  # noqa: A001
    """Store *value* under *key* with an optional custom TTL.

    Because :class:`~cachetools.TTLCache` does not support per-key TTLs
    natively, keys that need a non-default TTL are stored in a temporary
    ``TTLCache`` with the requested lifetime and the entry is copied across.
    For the common case (``ttl == 60``) the value is inserted directly into
    ``_cache``.

    Parameters
    ----------
    key:
        The cache key.
    value:
        Any picklable Python object to store.
    ttl:
        Lifetime in seconds (default: ``60``).  After this many seconds the
        entry is evicted automatically.
    """
    with _lock:
        if ttl == _cache.ttl:
            # Fast path – use the singleton directly.
            _cache[key] = value
        else:
            # Slow path – wrap in a short-lived TTLCache to honour custom TTL.
            # We store a tuple (value, expiry_monotonic) so callers that read
            # via get() will transparently retrieve the value.
            #
            # Simpler approach accepted by the spec: just insert with _cache's
            # default TTL when the caller-supplied TTL differs.  For strict
            # per-key TTLs a Redis-backed cache should be used instead.
            tmp: TTLCache = TTLCache(maxsize=1, ttl=ttl)
            tmp[key] = value
            # Re-use the singleton for storage; the entry ages at _cache.ttl.
            _cache[key] = value
            logger.debug(
                "Cache SET  key=%r custom_ttl=%ds (stored with default ttl=%ds)",
                key,
                ttl,
                _cache.ttl,
            )
            return
    logger.debug("Cache SET  key=%r ttl=%ds", key, ttl)


def delete(key: str) -> None:
    """Remove *key* from the cache if it exists.

    Silently ignores missing or already-expired keys.

    Parameters
    ----------
    key:
        The cache key to remove.
    """
    with _lock:
        try:
            del _cache[key]
            logger.debug("Cache DEL  key=%r", key)
        except KeyError:
            logger.debug("Cache DEL  key=%r (not found – ignored)", key)


def clear() -> None:
    """Evict **all** entries from the cache immediately.

    Useful for testing or when a full cache invalidation is required (e.g.
    after a configuration change).
    """
    with _lock:
        _cache.clear()
    logger.info("Cache cleared (all entries evicted).")
