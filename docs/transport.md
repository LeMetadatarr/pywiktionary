# Transport
<!-- agent-hint
covers: modes, arguments, environment variables
source: pywiktionary/transport.py
generated: no
verify: python ../.github/scripts/check_examples.py
see: api.md
-->

`Transport` wraps one `CloudflareSession` of [unblock_requests](https://github.com/LeMetadatarr/unblock_requests). It adds `format=json` and `formatversion=2`, sets a `User-Agent` with the name of the package. A direct request has a timeout of 30 seconds. A request through the FlareSolverr server has the time for one solve and 30 seconds more: 90 seconds at the start.

| Mode | How a request goes out |
| :--- | :--- |
| `curl_cffi` (default) | with the TLS fingerprint of a browser when `curl_cffi` is installed, else with `requests` |
| `requests` | with `requests` |
| `wayback` | the last copy of the Internet Archive |
| `flaresolverr` | through a FlareSolverr server |

```py
import pywiktionary as wikt

wikt.Wiktionary(transport="requests")
wikt.Wiktionary(wayback=True)
wikt.Wiktionary(flaresolverr_url="http://localhost:8191")
wikt.Transport(mode="curl_cffi", wayback_fallback=True)
```

| Variable | Meaning |
| :--- | :--- |
| `PYWIKTIONARY_TRANSPORT` | Mode |
| `PYWIKTIONARY_FLARESOLVERR_URL` | Server address, which also selects `flaresolverr` |
| `PYWIKTIONARY_FLARESOLVERR_TIMEOUT` | Milliseconds, 60,000 by default |
| `PYWIKTIONARY_WAYBACK_FALLBACK` | Use the archive when the live request fails |

An argument wins over a variable. Another mode name in `mode=` raises `ValueError`.

---
[← Prev](pronunciation.md) · [Home](index.md) · [Next →](dataset.md)
