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

import math
import time
from email.utils import parsedate_to_datetime
from typing import Any, Dict, Optional

import requests
from unblock_requests import CloudflareSession

from pywiktionary.errors import (
    AccessDenied,
    NotFound,
    Unavailable,
    UnreadableReply,
    also,
)
from pywiktionary.version import __version__

WIKI = "en.wiktionary.org"
API_ENDPOINT = "https://en.wiktionary.org/w/api.php"
ENV_PREFIX = "PYWIKTIONARY"

_USER_AGENT = (
    f"pywiktionary/{__version__} (LeMetadatarr metadata client; "
    "https://github.com/LeMetadatarr/pywiktionary)"
)

_VALID_MODES = {"requests", "curl_cffi", "wayback", "flaresolverr"}

# a wrong URL or header is a fault of the caller, under requests and curl_cffi
_CALLER_FAULTS = {"MissingSchema", "InvalidSchema", "InvalidURL", "InvalidHeader"}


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
        An ``error`` object of the API is part of the returned JSON.

        Raises:
            Unavailable: no usable answer. :class:`AccessDenied` for 401 / 403.
            NotFound: HTTP 404 with JSON.
            UnreadableReply: the reply is not JSON.
        """
        query: Dict[str, Any] = {"format": "json", "formatversion": "2"}
        query.update({k: v for k, v in params.items() if v is not None})
        item = query.get("page") or query.get("title") or query.get("srsearch")
        what = f"wiktionary {query.get('action')}" + (f" {item!r}" if item else "")
        try:
            r = self.session.get(API_ENDPOINT, params=query, timeout=30)
            r.raise_for_status()
        except (requests.RequestException, OSError, RuntimeError) as exc:
            if _CALLER_FAULTS.intersection(c.__name__ for c in type(exc).__mro__):
                raise
            raise _request_error(what, exc) from exc
        try:
            return r.json()
        except ValueError as exc:  # not JSON, or a number over Python's limit
            doc = getattr(exc, "doc", None)
            args = (f"{what}: not JSON",) if doc is None else (
                f"{what}: not JSON", doc, exc.pos)
            error = also(UnreadableReply, type(exc))(*args)
            error.response = r
            raise error from exc
        except RecursionError as exc:
            raise also(UnreadableReply, RecursionError)(f"{what}: {exc}") from exc


def retry_after_seconds(headers) -> Optional[float]:
    """``Retry-After`` in seconds, from a number or a date; else ``None``."""
    value = str(headers.get("Retry-After") or "").strip()
    if value.isdecimal():
        seconds = float(value)
        return seconds if math.isfinite(seconds) else None
    try:
        return max(0.0, parsedate_to_datetime(value).timestamp() - time.time())
    except (TypeError, ValueError, OverflowError):
        return None


def _request_error(what: str, exc: Exception) -> Unavailable:
    """The package error for *exc*, which is also of the class of *exc*."""
    response = getattr(exc, "response", None)
    status = getattr(response, "status_code", None)
    headers = getattr(response, "headers", None) or {}
    if status is not None and status < 300:
        status = None  # curl_cffi: the transfer failed after the headers
    kind = Unavailable
    if status in (401, 403) and "html" not in headers.get("Content-Type", ""):
        kind = AccessDenied
    elif status == 404:
        try:
            response.json()
            kind = NotFound
        except (ValueError, RecursionError):
            pass  # a block page, not an answer
    error = also(kind, type(exc))(f"{what}: {type(exc).__name__}: {exc}")
    error.__dict__.update(exc.__dict__)  # response, request, code
    if isinstance(exc, OSError) and exc.errno is not None:
        error.errno, error.strerror = exc.errno, exc.strerror
    error.status = status
    error.retry_after = retry_after_seconds(headers) if status in (429, 503) else None
    return error


_DEFAULT_TRANSPORT: Optional[Transport] = None


def default_transport() -> Transport:
    """Return the shared, environment-driven :class:`Transport`."""
    global _DEFAULT_TRANSPORT
    if _DEFAULT_TRANSPORT is None:
        _DEFAULT_TRANSPORT = Transport()
    return _DEFAULT_TRANSPORT
