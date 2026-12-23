# Errors

All classes are in `pywiktionary.errors` and are exported by `pywiktionary`.

| Class | When |
| :--- | :--- |
| `WiktionaryError` | Base class of every error that the package raises |
| `Unavailable` | No usable answer: time limit, connection, 429, 5xx, a block page, or an API error such as `ratelimited`, `maxlag` or `readonly` |
| `AccessDenied` | Subclass of `Unavailable`: HTTP 401 or 403 without a block page, or the API refuses the request |
| `NotFound` | HTTP 404 with JSON |
| `UnreadableReply` | The reply is not JSON, or does not have the parts that the call reads |

`Unavailable.status` is the HTTP status or `None`. `Unavailable.retry_after` is
the `Retry-After` of a 429 or 503 in seconds, or `None`.

An error class also inherits the class of its cause, which is `__cause__`. So an
`except` for `requests.HTTPError`, `requests.ConnectionError`,
`requests.Timeout`, `RuntimeError` or a JSON error still catches it. A wrong URL
or header stays the error of the transport.

## No result and failure

| Case | Result |
| :--- | :--- |
| The page does not exist, or its title cannot exist | `get_word` and `get_page` give `None` |
| The page has no section for the language | `get_word` gives `None` |
| A blank title or query | `None` or `[]`, without a request |
| The API refuses an argument | `ValueError` |
| Any other failure | an error from the table above |

One failure does not raise: a Pronunciation section that cannot be expanded
gives no values from its templates, and the package logs a warning.
