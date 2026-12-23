"""The errors of this package.

An error class also inherits the class of the error that caused it, so an
``except`` for the error of ``requests``, of the session or of the JSON parser
still catches it.
"""
from __future__ import annotations

from functools import lru_cache
from typing import Optional

import requests


class WiktionaryError(Exception):
    """Base class of every error that this package raises."""


class NotFound(WiktionaryError, requests.HTTPError):
    """The server answered HTTP 404 with JSON.

    A page that does not exist is not an error: ``get_page`` and ``get_word``
    give ``None`` for it.
    """

    status: Optional[int] = None
    retry_after: Optional[float] = None


class Unavailable(WiktionaryError, requests.RequestException):
    """No usable answer: time limit, connection, 429, 5xx, a block page or an
    API error such as a rate limit."""

    status: Optional[int] = None
    retry_after: Optional[float] = None


class AccessDenied(Unavailable):
    """The request is refused: HTTP 401 or 403 without a block page."""


class UnreadableReply(WiktionaryError, ValueError, RuntimeError):
    """The reply is not what the call expects."""

    status: Optional[int] = None
    retry_after: Optional[float] = None


def _restore(kind: type, error: type, args: tuple, os_fields=()) -> BaseException:
    """An unpickled error of the class that :func:`also` makes."""
    cls = also(kind, error)
    exc = cls.__new__(cls)
    exc.args = args
    if os_fields:  # not part of __dict__
        exc.errno, exc.strerror = os_fields
    return exc


@lru_cache(maxsize=None)
def also(kind: type, error: type) -> type:
    """*kind* as a subclass of *error* too, so ``except error`` catches it."""
    def reduce(self):
        errno = getattr(self, "errno", None)
        os_fields = () if errno is None else (errno, self.strerror)
        return _restore, (kind, error, self.args, os_fields), self.__dict__

    try:
        return type(kind.__name__, (kind, error), {"__reduce__": reduce})
    except TypeError:  # Python cannot join the two
        return kind
