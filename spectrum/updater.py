"""Daily data update: DXOMARK (phone list + scores) -> Wikidata (specs) -> iFixit (repairability).

Each source is independent: if one fails after its retries, the others still run and the old data stays.
The scheduler simply calls this again the next day.
"""
import hashlib
import logging
import re
import time
from datetime import datetime, timedelta, timezone

from .extensions import db
from flask import current_app

from . import images
from .importers import dxomark, gsmarena, http, ifixit, wikidata
from .models import Phone

log = logging.getLogger(__name__)

IFIXIT_BATCH = 60  # phones asked per run, to stay polite; the rest are picked up on the next days
IFIXIT_RECHECK = timedelta(days=30)


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


def _full(brand, model):
    return model if model.lower().startswith(brand.lower()) else f"{brand} {model}"


def sync_dxomark(rows):
    """Create or update phones from DXOMARK rows. Returns (created, updated)."""
    created = updated = 0
    for r in rows:
        if not r["brand"] or not r["model"]:
            continue
        slug = slugify(f"{r['brand']}-{r['model']}")
        p = db.session.scalar(db.select(Phone).where(Phone.slug == slug))
        if p is None:
            p = Phone(slug=slug, brand=r["brand"], name=r["model"], specs={})
            db.session.add(p)
            created += 1
        else:
            updated += 1
        p.release_year = int(r["date"][:4])
        p.dxo_url = r["url"] or p.dxo_url
        p.dxo_camera = r["camera"]
        p.dxo_display = r["display"]
        p.dxo_selfie = r["selfie"]
        p.specs = p.specs or {}
        p.specs.setdefault("General", {})["Released"] = r["date"]
    db.session.commit()
    return created, updated


def sync_wikidata(by_name):
    matched = 0
    for p in db.session.scalars(db.select(Phone)):
        hit = by_name.get(wikidata.norm(_full(p.brand, p.name)))
        if not hit:
            continue
        specs = dict(p.specs or {})
        for group, fields in hit["specs"].items():
            specs[group] = {**specs.get(group, {}), **fields}
        p.specs = specs  # reassign so SQLAlchemy sees the JSON change
        p.wikidata_id = hit["wikidata_id"]
        matched += 1
    db.session.commit()
    return matched


def sync_ifixit(lookup=ifixit.repairability, pause=0.5, now=None):
    now = now or datetime.now(timezone.utc)
    cutoff = now - IFIXIT_RECHECK
    todo = db.session.scalars(
        db.select(Phone)
        .where(Phone.ifixit_checked_at.is_(None) | (Phone.ifixit_checked_at < cutoff.replace(tzinfo=None)))
        .order_by(Phone.ifixit_checked_at.is_(None).desc(), Phone.release_year.desc())
        .limit(IFIXIT_BATCH)
    ).all()
    found = 0
    for p in todo:
        try:
            score, url = lookup(p.full_name, p.name)
        except Exception as e:  # one phone failing must not stop the batch
            log.warning("iFixit lookup failed for %s: %s", p.full_name, e)
            continue
        p.ifixit_score, p.ifixit_url = score, url or p.ifixit_url
        p.ifixit_checked_at = now.replace(tzinfo=None)
        found += score is not None
        db.session.commit()
        time.sleep(pause)
    return len(todo), found


# brands that GSMArena files under another maker's listing
BRAND_ALIAS = {"poco": "xiaomi", "blackshark": "xiaomi", "nubia": "zte"}
GSMARENA_BATCH = 40  # phone pages read per run; the rest follow on the next days
GSMARENA_RECHECK = timedelta(days=90)


# bracket notes that only say which chip or battery a regional version has: the phone looks the same
CHIP_VARIANT = re.compile(r"\s*\((?:[^)]*(?:exynos|snapdragon|mediatek|dimensity|qualcomm|global|china|mah)[^)]*)\)", re.I)


def share_variant_photos():
    """Chip/battery variants of one phone (Galaxy S22 Exynos / Snapdragon) use the same photo.

    A variant without a photo copies it from a sibling that has one. No network needed.
    """
    groups = {}
    for p in db.session.scalars(db.select(Phone)):
        groups.setdefault((p.brand, gsmarena.norm(CHIP_VARIANT.sub("", p.name))), []).append(p)
    shared = 0
    for members in groups.values():
        donor = next((p for p in members if p.image_file and p.image_url), None)
        if donor is None:
            continue
        for p in members:
            if not p.image_file:
                p.image_url, p.image_file = donor.image_url, donor.image_file
                p.gsmarena_url = p.gsmarena_url or donor.gsmarena_url
                shared += 1
    db.session.commit()
    return shared


def _loose(s):
    """Name without bracket notes and without 5G/LTE/4G labels: 'Galaxy A54 5G' -> 'galaxya54'."""
    s = re.sub(r"\([^)]*\)", " ", s or "")
    s = re.sub(r"\b(?:5g|4g|lte)\b", " ", s, flags=re.I)
    return gsmarena.norm(s)


def _match_listing(p, listing):
    """Find this phone's GSMArena page in a brand listing.

    1) exact normalised name (a chip variant such as "(Exynos)" is dropped, GSMArena lists one entry for those);
    2) otherwise a loose match that ignores 5G/LTE labels and bracket notes, accepted only if exactly ONE entry fits,
       so "Galaxy S10" is never confused with "Galaxy S10 5G".
    """
    plain = CHIP_VARIANT.sub("", p.name).strip()
    wanted = {gsmarena.norm(p.name), gsmarena.norm(p.full_name), gsmarena.norm(plain), gsmarena.norm(_full(p.brand, plain))}
    for name, href in listing:
        n = gsmarena.norm(name)
        if n in wanted or gsmarena.norm(p.brand) + n in wanted:
            return href
    loose_wanted = {_loose(p.name), _loose(p.full_name)}
    hits = [(name, href) for name, href in listing
            if _loose(name) in loose_wanted or _loose(_full(p.brand, name)) in loose_wanted]
    if len(hits) > 1:
        # GSMArena names the 5G model plainly and tags the other ("Redmi Note 13" vs "Redmi Note 13 4G"; "Galaxy A15"
        # vs "Galaxy A15 5G"). Our label says which one we mean, so drop the entries that carry the other label.
        ours = p.name.lower()
        other = []
        if re.search(r"\b5g\b", ours):
            other = [r"\b4g\b", r"\blte\b"]
        elif re.search(r"\b(?:4g|lte)\b", ours):
            other = [r"\b5g\b"]
        tagged = [(n, h) for n, h in hits if any(re.search(pat, n.lower()) for pat in other)]
        if other and tagged:  # only when the other label really exists as a sibling entry: that is the evidence
            hits = [(n, h) for n, h in hits if (n, h) not in tagged]
    return hits[0][1] if len(hits) == 1 else None


def cached_listing(slug, brand_id, max_age=timedelta(days=3)):
    """Brand listing from disk if it is fresh, otherwise read it from GSMArena (dozens of polite requests) and save it."""
    import json
    import os

    path = os.path.join(current_app.instance_path, "gsmarena_listings", f"{slug}-{brand_id}.json")
    try:
        if datetime.now() - datetime.fromtimestamp(os.path.getmtime(path)) < max_age:
            return [tuple(r) for r in json.load(open(path, encoding="utf8"))]
    except (OSError, ValueError):
        pass
    rows = gsmarena.fetch_listing(slug, brand_id)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(rows, open(path, "w", encoding="utf8"))
    return rows


def sync_gsmarena(brands=gsmarena.fetch_brands, listing=cached_listing, specs=gsmarena.fetch_specs,
                  pause=3.0, now=None):
    """Find GSMArena pages via brand listings, then read specs for a batch of phones. Stops cleanly if blocked."""
    now = (now or datetime.now(timezone.utc)).replace(tzinfo=None)
    todo = db.session.scalars(
        db.select(Phone)
        .where(Phone.gsmarena_checked_at.is_(None) | (Phone.gsmarena_checked_at < now - GSMARENA_RECHECK))
        .order_by(Phone.gsmarena_checked_at.is_(None).desc(), Phone.release_year.desc())
        .limit(GSMARENA_BATCH)
    ).all()
    if not todo:
        return 0, 0
    known, cache, done, matched = brands(), {}, 0, 0
    try:
        for p in todo:
            if not p.gsmarena_url:
                key = gsmarena.norm(p.brand)
                b = known.get(BRAND_ALIAS.get(key, key))
                if b:
                    if b not in cache:
                        cache[b] = listing(*b)
                        time.sleep(pause)
                    path = _match_listing(p, cache[b])
                    p.gsmarena_url = (gsmarena.BASE + path) if path else None
            if p.gsmarena_url:
                data = specs(p.gsmarena_url.removeprefix(gsmarena.BASE))
                merged = dict(p.specs or {})
                for group, fields in data.items():
                    merged[group] = {**merged.get(group, {}), **fields}
                p.specs = merged
                matched += 1
                time.sleep(pause)
            p.gsmarena_checked_at = now
            done += 1
            db.session.commit()
    except gsmarena.Blocked as e:
        db.session.commit()
        log.warning("GSMArena showed a bot challenge (%s); stopping for today", e)
    return done, matched


def image_candidates(url):
    """The photo URL, then the same path on dxomark.com: some entries point at .cn/.fr hosts that often do not load."""
    m = re.match(r"(https?://)(www\.dxomark\.(?:cn|fr))(/.*)", url or "")
    return [url, f"{m.group(1)}www.dxomark.com{m.group(3)}"] if m else [url]


def image_dir():
    import os

    path = current_app.config.get("PHONE_IMAGE_DIR") or os.path.join(current_app.instance_path, "phone_images")
    os.makedirs(path, exist_ok=True)
    return path


def sync_images(fetch=None, pause=0.3, limit=None):
    """Download each phone's photo once, cut out the white background and keep our own copy.

    The file name contains a hash of the source URL, so a new source photo is picked up automatically.
    Returns (processed, background_removed, failed). Failed phones simply show the placeholder.
    """
    import os

    fetch = fetch or (lambda url: http.get(url, headers={"User-Agent": http.BROWSER_UA}, tries=2, base_delay=3).content)
    folder, done, cut, failed = image_dir(), 0, 0, 0
    todo = db.session.scalars(db.select(Phone).where(Phone.image_url.isnot(None))).all()
    for p in todo:
        name = f"{p.slug}-{hashlib.sha1(p.image_url.encode()).hexdigest()[:8]}.webp"
        if p.image_file == name and os.path.exists(os.path.join(folder, name)):
            continue
        if limit is not None and done + failed >= limit:
            break
        try:
            data = None
            for candidate in image_candidates(p.image_url):
                try:
                    data = fetch(candidate)
                    break
                except Exception as e:
                    log.warning("photo for %s failed at %s: %s", p.full_name, candidate, str(e)[:80])
            if data is None:
                raise RuntimeError("no source worked")
            data, removed = images.cutout(data)
        except Exception as e:  # a broken photo must not stop the batch
            log.warning("photo for %s skipped: %s", p.full_name, e)
            failed += 1
            continue
        with open(os.path.join(folder, name), "wb") as f:
            f.write(data)
        p.image_file = name
        db.session.commit()
        done += 1
        cut += removed
        time.sleep(pause)
    return done, cut, failed


GSM_PHOTO_BATCH = 40
GSM_PHOTO_RECHECK = timedelta(days=90)


def sync_gsmarena_photos(photo=gsmarena.fetch_photo, pause=3.0, now=None, batch=None):
    """Use GSMArena's first press picture (front, back and side on white) as the phone's photo: one consistent style.

    DXOMARK's own pictures are close-ups and crops, so they are not used. Phones without a GSMArena photo show a
    placeholder. Stops for the day if GSMArena shows a bot challenge.
    """
    now = (now or datetime.now(timezone.utc)).replace(tzinfo=None)
    todo = db.session.scalars(
        db.select(Phone).where(
            Phone.gsmarena_url.isnot(None),
            Phone.gsm_photo_checked_at.is_(None) | (Phone.gsm_photo_checked_at < now - GSM_PHOTO_RECHECK))
        .order_by(Phone.gsm_photo_checked_at.is_(None).desc(), Phone.release_year.desc())
        .limit(batch or GSM_PHOTO_BATCH)).all()
    found = 0
    try:
        for p in todo:
            url = photo(p.gsmarena_url.removeprefix(gsmarena.BASE))
            if url:
                p.image_url, found = url, found + 1
            p.gsm_photo_checked_at = now
            db.session.commit()
            time.sleep(pause)
    except gsmarena.Blocked as e:
        db.session.commit()
        log.warning("GSMArena showed a bot challenge (%s); photos continue another day", e)
    return len(todo), found


def run_update(sources=None):
    """Run every source; return a summary dict. `sources` lets tests inject fakes."""
    src = {"dxomark": dxomark.fetch, "wikidata": wikidata.fetch, "gsmarena": sync_gsmarena, "gsm_photos": sync_gsmarena_photos, "images": sync_images, "share_photos": share_variant_photos,
           "ifixit": sync_ifixit,
           **(sources or {})}
    summary = {}
    for name in ("dxomark", "wikidata", "gsmarena", "gsm_photos", "images", "share_photos", "ifixit"):
        try:
            if name == "dxomark":
                summary[name] = sync_dxomark(src[name]())
            elif name == "wikidata":
                summary[name] = sync_wikidata(src[name]())
            else:
                summary[name] = src[name]()
        except Exception as e:
            db.session.rollback()
            log.exception("update step %s failed; will retry on the next run", name)
            summary[name] = f"failed: {e}"
    return summary
