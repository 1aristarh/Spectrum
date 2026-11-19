"""One-off refresh after the photo-source change and the '+' name fix. Run from the project root with PYTHONPATH=."""
import logging
import os
import time

from spectrum import create_app, updater
from spectrum.extensions import db
from spectrum.models import Phone

logging.basicConfig(level=logging.WARNING)
app = create_app()


def stamp(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)


with app.app_context():
    # 1. phones whose names contain '+' may have been matched to the wrong model: start them over
    for p in db.session.scalars(db.select(Phone).where(Phone.name.contains("+"))):
        keep = {"General": {"Released": (p.specs or {}).get("General", {}).get("Released")}}
        p.specs, p.gsmarena_url, p.gsmarena_checked_at = keep, None, None
        p.ifixit_score = p.ifixit_url = p.ifixit_checked_at = None
        p.wikidata_id = None
    # 2. phones that were never matched get another try (the listing is now read page by page to the end)
    for p in db.session.scalars(db.select(Phone).where(Phone.gsmarena_url.is_(None))):
        p.gsmarena_checked_at = None
    db.session.commit()

    updater.GSMARENA_BATCH = 1000
    stamp(f"specs + matching: {updater.sync_gsmarena(pause=3.0)}")
    stamp(f"photo urls: {updater.sync_gsmarena_photos(batch=1000, pause=3.0)}")
    stamp(f"images: {updater.sync_images(pause=0.2)}")

    # 3. DXOMARK close-ups are not used any more: phones with no GSMArena photo get the placeholder
    folder = updater.image_dir()
    for p in db.session.scalars(db.select(Phone).where(Phone.image_url.like("%dxomark%"))):
        p.image_url, p.image_file = None, None
    db.session.commit()
    used = {p.image_file for p in db.session.scalars(db.select(Phone)) if p.image_file}
    removed = 0
    for name in os.listdir(folder):
        if name not in used:
            os.remove(os.path.join(folder, name))
            removed += 1
    stamp(f"cleaned {removed} old files")

    updater.IFIXIT_BATCH = 100
    stamp(f"ifixit re-check: {updater.sync_ifixit(pause=0.4)}")
    total = db.session.scalar(db.select(db.func.count(Phone.id)))
    withimg = db.session.scalar(db.select(db.func.count(Phone.id)).where(Phone.image_file.isnot(None)))
    stamp(f"DONE: {withimg} of {total} phones have a GSMArena photo")
