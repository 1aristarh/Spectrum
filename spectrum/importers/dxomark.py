"""DXOMARK: the /smartphones/ page embeds every phone as `var smartphonesAsJson = [...]`."""
import json

from . import http

URL = "https://www.dxomark.com/smartphones/"
MARKER = "var smartphonesAsJson = "
SINCE = "2019-01-01"


def parse(html):
    """Return a list of normalised phone dicts from the page HTML."""
    i = html.find(MARKER)
    if i < 0:
        raise ValueError("DXOMARK page layout changed: smartphonesAsJson not found")
    data, _ = json.JSONDecoder().raw_decode(html[i + len(MARKER):])
    out = []
    for d in data:
        date = d.get("launch_date") or ""
        if not date or date < SINCE:
            continue
        out.append({
            "brand": d.get("brand") or "",
            "model": d.get("model") or d.get("name") or "",
            "name": d.get("name") or "",
            "date": date,
            "image": d.get("image"),
            "url": ("https://www.dxomark.com" + d["link"]) if d.get("link") else None,
            "display": (d.get("display") or {}).get("score") if isinstance(d.get("display"), dict) else d.get("displayScore"),
            "selfie": d.get("selfieScore"),
            "camera": (d.get("mobile") or {}).get("score") if isinstance(d.get("mobile"), dict) else d.get("mobileScore"),
        })
    return out


def fetch():
    return parse(http.get(URL, headers={"User-Agent": http.BROWSER_UA}).text)
