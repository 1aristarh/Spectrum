"""Photos first for the phones already matched to GSMArena, so the site looks right quickly."""
import logging
import time

from spectrum import create_app, updater
from spectrum.extensions import db
from spectrum.models import Phone

logging.basicConfig(level=logging.WARNING)
app = create_app()


def stamp(msg):
    print(time.strftime("%H:%M:%S"), msg, flush=True)


with app.app_context():
    stamp(f"photo urls: {updater.sync_gsmarena_photos(batch=1000, pause=2.0)}")
    stamp(f"images: {updater.sync_images(pause=0.1)}")
    # a phone that now has a GSMArena photo no longer needs its old DXOMARK one
    n = db.session.scalar(db.select(db.func.count(Phone.id)).where(Phone.image_url.like("%gsmarena%")))
    stamp(f"DONE: {n} phones now use a GSMArena photo")
