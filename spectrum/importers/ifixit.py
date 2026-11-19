"""iFixit official API: search a device, then read its repairability score (None when iFixit has no score)."""
import re

from . import http

API = "https://www.ifixit.com/api/2.0"


from .names import norm  # noqa: E402  (shared across sources)


def find_title(results, wanted):
    """Pick the search result whose title equals the wanted name (ignoring case/punctuation)."""
    w = norm(wanted)
    for r in results:
        if r.get("namespace") == "CATEGORY" and norm(r.get("title", "")) == w:
            return r["title"]
    return None


def repairability(full_name, model=None):
    """Return (score, url) for a phone; (None, None) if iFixit has no such device.

    iFixit titles vary ("Samsung Galaxy S24" but "iPhone 15"), so both the full and the bare model name are tried.
    """
    title = None
    for query in dict.fromkeys([full_name, model] if model else [full_name]):  # full name first, then bare model
        res = http.get(f"{API}/search/{query}", params={"filter": "device"}).json().get("results", [])
        title = find_title(res, full_name) or (find_title(res, model) if model else None)
        if title:
            break
    if not title:
        return None, None
    wiki = http.get(f"{API}/wikis/CATEGORY/{title.replace(' ', '_')}").json()
    score = wiki.get("repairability_score")
    return (float(score) if score is not None else None), f"https://www.ifixit.com/Device/{title.replace(' ', '_')}"
