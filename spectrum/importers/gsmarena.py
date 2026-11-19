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


def norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def parse_brands(html):
    """{normalised brand: (listing path, brand id)}."""
    out = {}
    for slug, brand_id, name in re.findall(r'<a href="([a-z0-9_-]+)-phones-(\d+)\.php">([^<]+)<', html):
        out[norm(unescape(name))] = (slug, brand_id)
    return out


def parse_listing(html):
    """[(phone name, phone page path)] from one brand listing page."""
    return [(unescape(re.sub(r"<[^>]+>", "", n)).strip(), href)
            for href, n in re.findall(r'<li>\s*<a href="([a-z0-9_]+-\d+\.php)">.*?<strong>(.*?)</strong>', html, re.S)]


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


def fetch_listing(slug, brand_id, max_pages=4):
    out = []
    for page in range(1, max_pages + 1):
        try:
            rows = parse_listing(_text(listing_url(slug, brand_id, page), 0))
        except http.requests.HTTPError:
            break  # past the last page
        if not rows:
            break
        out += rows
    return out


def fetch_specs(path):
    return parse_specs(_text(path, 0))
