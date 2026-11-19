import io

import numpy as np
import pytest
from PIL import Image

from spectrum import create_app, images, updater
from spectrum.extensions import db
from spectrum.models import Phone


def photo(bg=(255, 255, 255), size=(200, 150)):
    """A 'phone': dark body with a white hole inside, on a plain backdrop."""
    im = Image.new("RGB", size, bg)
    px = im.load()
    for x in range(70, 130):
        for y in range(25, 125):
            px[x, y] = (20, 30, 60)
    for x in range(90, 110):  # a white part inside the phone must survive
        for y in range(60, 80):
            px[x, y] = (255, 255, 255)
    b = io.BytesIO()
    im.save(b, "JPEG", quality=95)
    return b.getvalue()


def alpha_of(webp):
    return np.array(Image.open(io.BytesIO(webp)).convert("RGBA"))[:, :, 3]


def test_white_background_becomes_transparent_and_phone_is_kept():
    out, removed = images.cutout(photo())
    assert removed
    a = alpha_of(out)
    assert a[0, 0] == 0 and a[-1, -1] == 0  # corners are transparent
    h, w = a.shape
    assert a[h // 2, w // 2] > 200  # the phone itself is opaque
    assert a.shape[1] < 200  # cropped to the phone, not the full frame


def test_white_inside_the_phone_is_not_cut_out():
    out, _ = images.cutout(photo())
    a = alpha_of(out)
    h, w = a.shape
    # the white part sits in the middle of the phone and is surrounded by dark pixels, so it stays opaque
    assert a[int(h * 0.5), int(w * 0.5)] > 200


def test_non_white_backdrop_is_left_alone():
    out, removed = images.cutout(photo(bg=(40, 90, 160)))
    assert removed is False and Image.open(io.BytesIO(out)).mode == "RGB"


def test_all_white_picture_falls_back_to_the_original():
    b = io.BytesIO()
    Image.new("RGB", (50, 50), "white").save(b, "JPEG")
    assert images.cutout(b.getvalue())[1] is False


@pytest.fixture()
def app(tmp_path):
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://", "PHONE_IMAGE_DIR": str(tmp_path)})
    with app.app_context():
        db.create_all()
        yield app


def test_sync_images_saves_once_skips_unchanged_and_survives_failures(app, tmp_path):
    db.session.add_all([Phone(slug="a-one", brand="A", name="One", image_url="http://x/1.jpg"),
                        Phone(slug="a-two", brand="A", name="Two", image_url="http://x/2.jpg"),
                        Phone(slug="a-none", brand="A", name="None")])
    db.session.commit()
    calls = []

    def fetch(url):
        calls.append(url)
        if url.endswith("2.jpg"):
            raise RuntimeError("404")
        return photo()

    assert updater.sync_images(fetch=fetch, pause=0) == (1, 1, 1)
    one = db.session.scalar(db.select(Phone).where(Phone.slug == "a-one"))
    assert one.image_file.startswith("a-one-") and (tmp_path / one.image_file).exists()
    assert db.session.scalar(db.select(Phone).where(Phone.slug == "a-two")).image_file is None  # shows the placeholder
    calls.clear()
    updater.sync_images(fetch=fetch, pause=0)
    assert calls == ["http://x/2.jpg"]  # the finished one is not downloaded again, the failed one is retried
    old_name = one.image_file
    one.image_url = "http://x/new.jpg"  # a new source photo gets a new file name and is processed again
    db.session.commit()
    updater.sync_images(fetch=lambda u: photo(), pause=0)
    db.session.refresh(one)
    assert one.image_file != old_name and (tmp_path / one.image_file).exists()


def test_served_image_and_placeholder(app, tmp_path):
    db.session.add_all([Phone(slug="a-one", brand="Acme", name="One", image_file="a-one-12345678.webp"),
                        Phone(slug="a-two", brand="Beta", name="Two")])
    db.session.commit()
    (tmp_path / "a-one-12345678.webp").write_bytes(images.cutout(photo())[0])
    c = app.test_client()
    r = c.get("/img/phone/a-one-12345678.webp")
    assert r.status_code == 200 and r.mimetype == "image/webp" and "max-age=31536000" in r.headers["Cache-Control"]
    assert c.get("/img/phone/../../etc/passwd").status_code == 404
    page = c.get("/phones").get_data(as_text=True)
    assert 'src="/img/phone/a-one-12345678.webp"' in page  # our cut-out copy
    assert "phone-ph" in page and "BE" in page  # placeholder with the brand initials for the phone without a photo
    assert "dxomark.com" not in page  # no hotlinked third-party photos


def test_cn_and_fr_hosts_fall_back_to_dxomark_com(app, tmp_path):
    assert updater.image_candidates("https://www.dxomark.cn/a/b.jpg") == [
        "https://www.dxomark.cn/a/b.jpg", "https://www.dxomark.com/a/b.jpg"]
    assert updater.image_candidates("https://www.dxomark.com/a.jpg") == ["https://www.dxomark.com/a.jpg"]
    db.session.add(Phone(slug="cn-phone", brand="C", name="P", image_url="https://www.dxomark.cn/a/b.jpg"))
    db.session.commit()
    tried = []

    def fetch(url):
        tried.append(url)
        if ".cn" in url:
            raise OSError("cannot resolve")
        return photo()

    assert updater.sync_images(fetch=fetch, pause=0) == (1, 1, 0)
    assert tried == ["https://www.dxomark.cn/a/b.jpg", "https://www.dxomark.com/a/b.jpg"]


def test_phones_that_fill_the_frame_still_get_their_thin_white_edges_removed():
    """GSMArena composites often touch the frame: only slivers of white remain at the corners."""
    im = Image.new("RGB", (200, 150), (255, 255, 255))
    px = im.load()
    for x in range(4, 196):  # dark body covering almost the whole picture
        for y in range(3, 147):
            px[x, y] = (30, 40, 90)
    b = io.BytesIO()
    im.save(b, "JPEG", quality=95)
    out, removed = images.cutout(b.getvalue())
    assert removed is True and alpha_of(out)[0, 0] == 0
