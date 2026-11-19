# Data source spike (2026-11-19)

| Source | Method | Status |
|---|---|---|
| iFixit | official API `/api/2.0/wikis/CATEGORY/<Device>` -> `repairability_score` | works; some phones have no score (null) |
| DXOMARK | `/smartphones/` HTML has embedded JSON (camera, display, selfie scores + subscores, ~175/page) | works; robots.txt allows |
| GSMArena | `/<brand>-phones-<id>.php` listing + phone page with `data-spec` rows (~48 fields) | works with browser UA; risk of rate limiting, ToS grey area |
| PhoneArena | any request | 403 Cloudflare challenge; X-Frame-Options SAMEORIGIN -> no iframe. Link only. |
| Wikidata | SPARQL, ~2273 smartphone items | works, fields sparse; fallback only |

Decisions: no bypassing of PhoneArena protection; 360 = outbound link (or own viewer later);
polite scraping (delay, cache, retries with backoff), source links on a Sources page.
