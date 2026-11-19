"""GSMArena: full specs.

GSMArena protects its search with a Cloudflare Turnstile CAPTCHA, so we never use search. We read the public brand
listings to find each phone's page, then the phone page itself, slowly. If a challenge page ever appears we stop
(`Blocked`) and try again on a later day. We do not try to get around it.
"""
import re
from html import unescape

from . import http

BASE = "https://www.gsmarena.com/"
SKIP_GROUPS = {"Our Tests"}
SKIP_LABELS = {"Price", "Models", "SAR", "SAR EU"}


class Blocked(Exception):
    """GSMArena served a bot challenge; stop for today."""


def _text(url, pause):
    r = http.get(BASE + url, headers={"User-Agent": http.BROWSER_UA}, tries=2, base_delay=5)
    if "Turnstile" in r.text[:3000] or "turnstile/v0" in r.text[:3000]:
        raise Blocked(url)
    return r.text


from .names import norm  # noqa: E402  (shared across sources)


def parse_brands(html):
    """{normalised brand: (listing path, brand id)}."""
    out = {}
    # the link text is the brand name, sometimes followed by <br><span>NN devices</span>, sometimes wrapped in other tags
    for slug, brand_id, inner in re.findall(r'<a href="?([a-z0-9_-]+)-phones-(\d+)\.php"?[^>]*>(.*?)</a>', html, re.S):
        name = unescape(re.split(r"<", re.sub(r"^\s*(<[^>]+>\s*)*", "", inner), maxsplit=1)[0]).strip()
        if name:
            out.setdefault(norm(name), (slug, brand_id))
    return out


def parse_listing(html):
    """[(phone name, phone page path)] from one brand listing page."""
    return [(unescape(re.sub(r"<[^>]+>", "", n)).strip(), href)
            # the address may contain a plus sign: samsung_galaxy_s23+-12082.php
            for href, n in re.findall(r'<li>\s*<a href="([a-z0-9_+]+-\d+\.php)">.*?<strong>(.*?)</strong>', html, re.S)]


def listing_url(slug, brand_id, page):
    return f"{slug}-phones-{brand_id}.php" if page == 1 else f"{slug}-phones-f-{brand_id}-0-p{page}.php"


def parse_specs(html):
    """{group: {label: value}} from a phone page."""
    specs, group = {}, None
    pat = re.compile(
        r'<th[^>]*>(.*?)</th>|<td class="ttl">(?:<a[^>]*>)?(.*?)(?:</a>)?</td>\s*<td class="nfo"[^>]*>(.*?)</td>', re.S)
    for m in pat.finditer(html):
        if m.group(1) is not None:
            group = unescape(re.sub(r"<[^>]+>", "", m.group(1))).strip()
            continue
        label = unescape(re.sub(r"<[^>]+>", "", m.group(2))).strip().replace("\xa0", "")
        value = unescape(re.sub(r"\s*\n\s*", "; ", re.sub(r"<br\s*/?>", "\n", m.group(3)))).strip()
        value = re.sub(r"<[^>]+>", "", value).strip("; ")
        if not group or group in SKIP_GROUPS or label in SKIP_LABELS or not value or value == "-":
            continue
        specs.setdefault(group, {})[label or "Other"] = value
    return specs


def fetch_brands():
    return parse_brands(_text("makers.php3", 0))


def fetch_listing(slug, brand_id, max_pages=60, pause=2.5):
    """All pages of a brand listing (newest first), stopping at the first empty or repeated page."""
    import time

    out, seen = [], set()
    for page in range(1, max_pages + 1):
        try:
            rows = parse_listing(_text(listing_url(slug, brand_id, page), 0))
        except http.requests.HTTPError:
            break  # past the last page
        new = [r for r in rows if r[1] not in seen]
        if not new:
            break
        seen.update(r[1] for r in new)
        out += new
        time.sleep(pause)
    return out


def fetch_specs(path):
    return parse_specs(_text(path, 0))


def pictures_path(phone_path):
    """'samsung_galaxy_s24-12773.php' -> 'samsung_galaxy_s24-pictures-12773.php'."""
    m = re.fullmatch(r"([a-z0-9_+]+)-(\d+)\.php", phone_path)
    return f"{m.group(1)}-pictures-{m.group(2)}.php" if m else None


def parse_gallery(html):
    """Official press pictures from a phone's 'more pictures' page, in order (the first is the front/back composite)."""
    urls = re.findall(r'(https://fdn2?\.gsmarena\.com/vv/pics/[^"\s>]+\.(?:jpg|jpeg|png))', html)
    return list(dict.fromkeys(urls))


def fetch_photo(phone_path):
    """URL of the phone's main press picture, or None."""
    path = pictures_path(phone_path)
    if not path:
        return None
    gallery = parse_gallery(_text(path, 0))
    return gallery[0] if gallery else None
