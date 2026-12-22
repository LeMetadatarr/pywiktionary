"""HTTP transport for the English Wiktionary MediaWiki API.

``pywiktionary`` talks to a single surface: the **MediaWiki API** at
``https://en.wiktionary.org/w/api.php`` — a documented JSON endpoint. Every
request travels through the org transport :class:`unblock_requests.CloudflareSession`,
a drop-in ``requests.Session`` subclass that provides curl_cffi TLS
impersonation, an optional FlareSolverr proxy, and an Internet Archive fallback.

Transport is configurable two ways — **constructor kwargs** on
:class:`Transport` (or the high-level :class:`pywiktionary.Wiktionary` client),
or **environment variables** as fallback defaults (prefix ``PYWIKTIONARY_``).
Explicit kwargs always win over the environment.

Modes (passed straight to ``CloudflareSession``):

- ``curl_cffi`` *(default)* — live fetch with Chrome TLS impersonation when the
  ``stealth`` extra is installed, else plain ``requests``;
- ``requests`` — live fetch with plain ``requests``;
- ``wayback`` — fetch the latest Internet Archive snapshot;
- ``flaresolverr`` — fetch through a FlareSolverr proxy.

Environment fallbacks: ``PYWIKTIONARY_TRANSPORT``,
``PYWIKTIONARY_FLARESOLVERR_URL``, ``PYWIKTIONARY_FLARESOLVERR_TIMEOUT`` (ms),
``PYWIKTIONARY_WAYBACK_FALLBACK``.
"""
from __future__ import annotations

from typing import Any, Dict, Optional

from unblock_requests import CloudflareSession

from pywiktionary.version import __version__

WIKI = "en.wiktionary.org"
API_ENDPOINT = "https://en.wiktionary.org/w/api.php"
ENV_PREFIX = "PYWIKTIONARY"

_USER_AGENT = (
    f"pywiktionary/{__version__} (LeMetadatarr metadata client; "
    "https://github.com/LeMetadatarr/pywiktionary)"
)

_VALID_MODES = {"requests", "curl_cffi", "wayback", "flaresolverr"}


class Transport:
    """Resolves *how* the Wiktionary API is fetched, from explicit kwargs with
    environment fallbacks. Wraps a single :class:`CloudflareSession`.

    Args:
        mode:                 ``"requests"`` / ``"curl_cffi"`` / ``"wayback"`` /
                              ``"flaresolverr"``. ``None`` → resolve from the
                              environment, then auto.
        flaresolverr_url:     FlareSolverr base URL; setting this alone selects
                              the ``flaresolverr`` mode.
        flaresolverr_timeout_ms: per-request solve budget (default 60000).
        wayback_fallback:     fall back to the Wayback Machine on any live
                              failure. ``None`` → read the env flag.

    Example::

        from pywiktionary import Transport
        t = Transport(flaresolverr_url="http://localhost:8191")
        t = Transport(mode="wayback")          # force the Internet Archive
    """

    def __init__(self, *, mode: Optional[str] = None,
                 flaresolverr_url: Optional[str] = None,
                 flaresolverr_timeout_ms: Optional[int] = None,
                 wayback_fallback: Optional[bool] = None) -> None:
        if mode is not None and mode.lower() not in _VALID_MODES:
            raise ValueError(
                f"mode must be one of {sorted(_VALID_MODES)} or None, got {mode!r}")
        self.mode = mode.lower() if mode else None
        self.flaresolverr_url = flaresolverr_url
        self.flaresolverr_timeout_ms = flaresolverr_timeout_ms
        self.wayback_fallback = wayback_fallback
        self._session: Optional[CloudflareSession] = None

    # -- session ----------------------------------------------------------

    @property
    def session(self) -> CloudflareSession:
        """The shared, lazily-built :class:`CloudflareSession`."""
        if self._session is None:
            self._session = CloudflareSession(
                mode=self.mode,
                flaresolverr_url=self.flaresolverr_url,
                flaresolverr_timeout_ms=self.flaresolverr_timeout_ms,
                wayback_fallback=self.wayback_fallback,
                env_prefix=ENV_PREFIX,
            )
            self._session.headers.update({"User-Agent": _USER_AGENT})
        return self._session

    def _resolved_mode(self) -> str:
        """The transport mode that will actually be used (for introspection)."""
        return self.session._resolved_mode()

    # -- fetch ------------------------------------------------------------

    def get_json(self, **params: Any) -> Dict[str, Any]:
        """GET the MediaWiki API with query *params* and return parsed JSON.

        ``format=json`` and ``formatversion=2`` are supplied automatically.
        """
        query: Dict[str, Any] = {"format": "json", "formatversion": "2"}
        query.update({k: v for k, v in params.items() if v is not None})
        r = self.session.get(API_ENDPOINT, params=query, timeout=30)
        r.raise_for_status()
        return r.json()


_DEFAULT_TRANSPORT: Optional[Transport] = None


def default_transport() -> Transport:
    """Return the shared, environment-driven :class:`Transport`."""
    global _DEFAULT_TRANSPORT
    if _DEFAULT_TRANSPORT is None:
        _DEFAULT_TRANSPORT = Transport()
    return _DEFAULT_TRANSPORT
