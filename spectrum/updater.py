"""Daily data update: DXOMARK (phone list + scores) -> Wikidata (specs) -> iFixit (repairability).

Each source is independent: if one fails after its retries, the others still run and the old data stays.
The scheduler simply calls this again the next day.
"""
import logging
import re
import time
from datetime import datetime, timedelta, timezone

from .extensions import db
from .importers import dxomark, ifixit, wikidata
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
        p.image_url = r["image"] or p.image_url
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


def run_update(sources=None):
    """Run every source; return a summary dict. `sources` lets tests inject fakes."""
    src = {"dxomark": dxomark.fetch, "wikidata": wikidata.fetch, "ifixit": sync_ifixit, **(sources or {})}
    summary = {}
    for name in ("dxomark", "wikidata", "ifixit"):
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
