# Transport

Every request goes through the org transport
`unblock_requests.CloudflareSession`, a drop-in `requests.Session` subclass,
wrapped by `pywiktionary.Transport`. The Wiktionary MediaWiki API is a
documented JSON endpoint that requires no challenge-solving. The client uses
the transport for its uniform interface, curl_cffi TLS impersonation, and the
optional FlareSolverr proxy and Internet Archive fallback.

## Modes

| Mode | What it does |
|---|---|
| `curl_cffi` *(default)* | live fetch with Chrome TLS impersonation when the `stealth` extra is installed, else plain `requests` |
| `requests` | live fetch with plain `requests` |
| `wayback` | fetch the latest Internet Archive snapshot |
| `flaresolverr` | fetch through a FlareSolverr proxy |

## Configuring

Explicit kwargs win over environment variables.

```python
import pywiktionary as wikt

# pin a mode
client = wikt.Wiktionary(transport="requests")

# force the Internet Archive
client = wikt.Wiktionary(wayback=True)

# route through a FlareSolverr instance
client = wikt.Wiktionary(flaresolverr_url="http://localhost:8191")

# share one Transport across calls
t = wikt.Transport(mode="curl_cffi")
en = wikt.get_word("water", "English", transport=t)
```

## Environment fallbacks

Prefix `PYWIKTIONARY_`:

| Variable | Meaning |
|---|---|
| `PYWIKTIONARY_TRANSPORT` | default mode |
| `PYWIKTIONARY_FLARESOLVERR_URL` | FlareSolverr base URL |
| `PYWIKTIONARY_FLARESOLVERR_TIMEOUT` | per-request solve budget (ms) |
| `PYWIKTIONARY_WAYBACK_FALLBACK` | fall back to the archive on a live failure |

## Politeness

The MediaWiki API is shared infrastructure. The client sets a descriptive
`User-Agent` automatically. For bulk crawls, use
`dataset.build_corpus(..., delay=…)` (a delay between pages) instead of a
tight loop, and prefer a single shared `Transport` so the session is reused.

---
[← Pronunciation parsing](pronunciation.md) · [Home](../README.md) · [Dataset export →](dataset.md)
