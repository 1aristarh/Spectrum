import json
from datetime import datetime

import pytest

from spectrum import create_app, updater
from spectrum.extensions import db
from spectrum.importers import dxomark, ifixit, wikidata
from spectrum.importers import http as ihttp
from spectrum.models import Phone


@pytest.fixture()
def app():
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://"})
    with app.app_context():
        db.create_all()
        yield app


ROW = {"brand": "Apple", "model": "iPhone 15", "name": "Apple iPhone 15", "date": "2023-09-22",
       "image": "http://x/i.png", "url": "http://x/p", "display": 135, "selfie": 130, "camera": 145}


def test_dxomark_parse_filters_old_and_reads_scores():
    data = [
        {"brand": "Apple", "model": "iPhone 15", "name": "Apple iPhone 15", "launch_date": "2023-09-22",
         "link": "/smartphones/Apple/iPhone-15", "mobileScore": 145, "selfieScore": 130,
         "mobile": {"score": 145}, "display": {"score": 135}},
        {"brand": "Google", "model": "Pixel 3", "launch_date": "2018-10-01", "mobileScore": 100},
        {"brand": "X", "model": "NoDate"},
    ]
    html = "<script>var smartphonesAsJson = " + json.dumps(data) + ";</script>"
    rows = dxomark.parse(html)
    assert len(rows) == 1 and rows[0]["camera"] == 145 and rows[0]["display"] == 135
    assert rows[0]["url"].endswith("/smartphones/Apple/iPhone-15")


def test_dxomark_layout_change_is_detected():
    with pytest.raises(ValueError):
        dxomark.parse("<html>nothing here</html>")


def test_sync_dxomark_creates_then_updates(app):
    assert updater.sync_dxomark([ROW]) == (1, 0)
    assert updater.sync_dxomark([{**ROW, "camera": 150}]) == (0, 1)
    p = db.session.scalar(db.select(Phone))
    assert p.slug == "apple-iphone-15" and p.dxo_camera == 150 and p.release_year == 2023


def test_wikidata_merge_keeps_other_specs(app):
    updater.sync_dxomark([ROW])
    bindings = [{"p": {"value": "http://www.wikidata.org/entity/Q1"}, "label": {"value": "Apple iPhone 15"},
                 "mass": {"value": "171"}, "height": {"value": "147.6"}, "width": {"value": "71.6"}}]
    assert updater.sync_wikidata(wikidata.parse(bindings)) == 1
    p = db.session.scalar(db.select(Phone))
    assert p.wikidata_id == "Q1" and p.specs["Body"]["Weight"] == "171 g"
    assert p.specs["General"]["Released"] == "2023-09-22"  # from DXOMARK, not lost


def test_ifixit_title_matching_is_exact():
    res = [{"namespace": "CATEGORY", "title": "iPhone 15 Pro"}, {"namespace": "CATEGORY", "title": "iPhone 15"}]
    assert ifixit.find_title(res, "Apple iPhone 15") is None  # brand-prefixed name misses; caller retries bare model
    assert ifixit.find_title(res, "iPhone 15") == "iPhone 15"


def test_sync_ifixit_marks_checked_and_survives_errors(app):
    updater.sync_dxomark([ROW, {**ROW, "model": "Pixel 8", "brand": "Google", "name": "Google Pixel 8"}])

    def lookup(name, model=None):
        if "Pixel" in name:
            raise RuntimeError("boom")
        return 7.0, "http://ifixit/x"

    checked, found = updater.sync_ifixit(lookup=lookup, pause=0)
    assert (checked, found) == (2, 1)
    phones = {p.name: p for p in db.session.scalars(db.select(Phone))}
    assert phones["iPhone 15"].ifixit_score == 7.0 and isinstance(phones["iPhone 15"].ifixit_checked_at, datetime)
    assert phones["Pixel 8"].ifixit_checked_at is None  # retried on the next run


def test_run_update_isolates_failures(app):
    def broken():
        raise RuntimeError("down")

    out = updater.run_update({"dxomark": lambda: [ROW], "wikidata": broken, "gsmarena": lambda: (0, 0), "gsm_photos": lambda: (0, 0), "images": lambda: (0, 0, 0), "share_photos": lambda: 0, "ifixit": lambda: (0, 0)})
    assert out["dxomark"] == (1, 0) and out["wikidata"].startswith("failed") and out["ifixit"] == (0, 0)


def test_http_retries_with_growing_delay(monkeypatch):
    waits, calls = [], []

    def fake_get(url, **kw):
        calls.append(1)
        raise ihttp.requests.ConnectionError("nope")

    monkeypatch.setattr(ihttp.requests, "get", fake_get)
    with pytest.raises(ihttp.requests.ConnectionError):
        ihttp.get("http://x", tries=3, base_delay=2, sleep=waits.append)
    assert len(calls) == 3 and waits == [2, 4]


LISTING_HTML = """<ul><li><a href="apple_iphone_15-12559.php"><img src="x"><strong>iPhone 15</strong></a></li>
<li><a href="apple_iphone_15_pro-12557.php"><img src="x"><strong>iPhone 15 Pro</strong></a></li></ul>"""
PHONE_HTML = """<table><tr><th rowspan="2" scope="row">Body</th><td class="ttl"><a href="#">Weight</a></td>
<td class="nfo" data-spec="weight">171 g (6.03 oz)</td></tr>
<tr><td class="ttl"><a href="#">Price</a></td><td class="nfo">$ 799</td></tr></table>
<table><tr><th>Display</th><td class="ttl"><a>Size</a></td><td class="nfo">6.1 inches<br>OLED</td></tr></table>"""


def test_gsmarena_parsers():
    from spectrum.importers import gsmarena
    assert gsmarena.parse_listing(LISTING_HTML) == [("iPhone 15", "apple_iphone_15-12559.php"),
                                                    ("iPhone 15 Pro", "apple_iphone_15_pro-12557.php")]
    specs = gsmarena.parse_specs(PHONE_HTML)
    assert specs == {"Body": {"Weight": "171 g (6.03 oz)"}, "Display": {"Size": "6.1 inches; OLED"}}  # price dropped
    assert gsmarena.parse_brands('<a href="apple-phones-48.php">Apple</a>') == {"apple": ("apple", "48")}


def test_sync_gsmarena_matches_listing_and_merges_specs(app):
    updater.sync_dxomark([ROW])
    done, matched = updater.sync_gsmarena(
        brands=lambda: {"apple": ("apple", "48")},
        listing=lambda slug, bid: [("iPhone 15", "apple_iphone_15-12559.php")],
        specs=lambda path: {"Body": {"Weight": "171 g"}}, pause=0)
    p = db.session.scalar(db.select(Phone))
    assert (done, matched) == (1, 1) and p.gsmarena_url.endswith("apple_iphone_15-12559.php")
    assert p.specs["Body"]["Weight"] == "171 g" and p.specs["General"]["Released"] == "2023-09-22"


def test_sync_gsmarena_stops_when_blocked_and_retries_later(app):
    from spectrum.importers import gsmarena
    updater.sync_dxomark([ROW, {**ROW, "model": "Pixel 8", "brand": "Google", "name": "Google Pixel 8"}])

    def blocked(path):
        raise gsmarena.Blocked(path)

    updater.sync_gsmarena(brands=lambda: {"apple": ("apple", "48"), "google": ("google", "107")},
                          listing=lambda s, b: [("iPhone 15", "a-1.php"), ("Pixel 8", "g-2.php")], specs=blocked, pause=0)
    assert all(p.gsmarena_checked_at is None for p in db.session.scalars(db.select(Phone)))  # tried again next run


def test_plus_models_are_not_confused_with_the_base_model(app):
    """Regression: 'Galaxy S23+' used to match 'Galaxy S23' because punctuation was stripped from names."""
    from spectrum.importers import gsmarena

    assert gsmarena.norm("Galaxy S23+") != gsmarena.norm("Galaxy S23") and gsmarena.norm("Mi 10 S") == gsmarena.norm("Mi 10S")
    updater.sync_dxomark([{**ROW, "brand": "Samsung", "model": "Galaxy S23+", "name": "Samsung Galaxy S23+"}])
    listing = [("Galaxy S23", "s23-1.php"), ("Galaxy S23+", "s23plus-2.php"), ("Galaxy S23 Ultra", "s23u-3.php")]
    updater.sync_gsmarena(brands=lambda: {"samsung": ("samsung", "9")}, listing=lambda s, b: listing,
                          specs=lambda path: {}, pause=0)
    assert db.session.scalar(db.select(Phone)).gsmarena_url.endswith("s23plus-2.php")


def test_gsmarena_photo_step_sets_photo_and_remembers_misses(app):
    from spectrum.importers import gsmarena

    assert gsmarena.pictures_path("samsung_galaxy_s24-12773.php") == "samsung_galaxy_s24-pictures-12773.php"
    html = '<img src="https://fdn2.gsmarena.com/vv/pics/a/a-1.jpg"> <img src="https://fdn2.gsmarena.com/vv/pics/a/a-2.jpg">'
    assert gsmarena.parse_gallery(html)[0].endswith("a-1.jpg")
    updater.sync_dxomark([ROW, {**ROW, "model": "Pixel 8", "brand": "Google", "name": "Google Pixel 8"}])
    for p in db.session.scalars(db.select(Phone)):
        p.gsmarena_url = gsmarena.BASE + p.slug + "-1.php"
    db.session.commit()
    result = updater.sync_gsmarena_photos(photo=lambda path: "https://x/a.jpg" if "iphone" in path else None, pause=0)
    assert result == (2, 1)
    phones = {p.name: p for p in db.session.scalars(db.select(Phone))}
    assert phones["iPhone 15"].image_url == "https://x/a.jpg" and phones["Pixel 8"].image_url is None
    assert updater.sync_gsmarena_photos(photo=lambda p: "never", pause=0) == (0, 0)  # both were checked: not asked again


def test_dxomark_sync_no_longer_sets_the_photo(app):
    updater.sync_dxomark([ROW])
    assert db.session.scalar(db.select(Phone)).image_url is None


def test_brand_parser_reads_every_layout():
    from spectrum.importers import gsmarena

    html = ('<a href="acer-phones-59.php">Acer<br><span>93 devices</span></a>'
            '<a href="blackshark-phones-107.php"><strong>Black Shark</strong><br><span>20 devices</span></a>'
            '<a href="xiaomi-phones-80.php">Xiaomi</a>')
    assert gsmarena.parse_brands(html) == {"acer": ("acer", "59"), "blackshark": ("blackshark", "107"), "xiaomi": ("xiaomi", "80")}


def test_chip_variants_match_the_single_gsmarena_entry(app):
    updater.sync_dxomark([{**ROW, "brand": "Samsung", "model": "Galaxy S10+ (Exynos)", "name": "Samsung Galaxy S10+ (Exynos)"},
                          {**ROW, "brand": "Samsung", "model": "Galaxy S10 5G (Exynos)", "name": "Samsung Galaxy S10 5G (Exynos)"}])
    listing = [("Galaxy S10", "s10-1.php"), ("Galaxy S10+", "s10plus-2.php"), ("Galaxy S10 5G", "s10-5g-3.php")]
    updater.sync_gsmarena(brands=lambda: {"samsung": ("samsung", "9")}, listing=lambda s, b: listing, specs=lambda path: {}, pause=0)
    got = {p.name: p.gsmarena_url.rsplit("/", 1)[-1] for p in db.session.scalars(db.select(Phone))}
    assert got == {"Galaxy S10+ (Exynos)": "s10plus-2.php", "Galaxy S10 5G (Exynos)": "s10-5g-3.php"}


def test_brand_parser_accepts_unquoted_hrefs():
    from spectrum.importers import gsmarena

    assert gsmarena.parse_brands("<a href=acer-phones-59.php>Acer<br><span>93 devices</span></a>") == {"acer": ("acer", "59")}


def test_poco_and_black_shark_are_found_under_xiaomi(app):
    updater.sync_dxomark([{**ROW, "brand": "POCO", "model": "X3 NFC", "name": "POCO X3 NFC"},
                          {**ROW, "brand": "Black Shark", "model": "Black Shark 3 Pro", "name": "Black Shark 3 Pro"}])
    listing = [("Poco X3 NFC", "poco-1.php"), ("Black Shark 3 Pro", "bs3pro-2.php"), ("Redmi Note 9", "r9-3.php")]
    updater.sync_gsmarena(brands=lambda: {"xiaomi": ("xiaomi", "80")}, listing=lambda s, b: listing, specs=lambda path: {}, pause=0)
    got = {p.name: p.gsmarena_url.rsplit("/", 1)[-1] for p in db.session.scalars(db.select(Phone))}
    assert got == {"X3 NFC": "poco-1.php", "Black Shark 3 Pro": "bs3pro-2.php"}


def test_loose_match_ignores_5g_but_never_guesses_between_two(app):
    updater.sync_dxomark([
        {**ROW, "brand": "Samsung", "model": "Galaxy A54 5G", "name": "Samsung Galaxy A54 5G"},
        {**ROW, "brand": "Samsung", "model": "Galaxy S10 5G", "name": "Samsung Galaxy S10 5G"},
        {**ROW, "brand": "Honor", "model": "Magic6 Lite (5300 mAh)", "name": "Honor Magic6 Lite (5300 mAh)"}])
    samsung = [("Galaxy A54", "a54-1.php"), ("Galaxy S10", "s10-2.php"), ("Galaxy S10+", "s10p-3.php")]  # no "S10 5G" entry
    honor = [("Magic6 Lite", "m6l-9.php")]
    updater.sync_gsmarena(brands=lambda: {"samsung": ("samsung", "9"), "honor": ("honor", "121")},
                          listing=lambda s, b: honor if s == "honor" else samsung, specs=lambda path: {}, pause=0)
    got = {p.name: (p.gsmarena_url or "").rsplit("/", 1)[-1] for p in db.session.scalars(db.select(Phone))}
    assert got["Galaxy A54 5G"] == "a54-1.php" and got["Magic6 Lite (5300 mAh)"] == "m6l-9.php"
    assert got["Galaxy S10 5G"] == "s10-2.php"  # only one loose candidate ("S10"; "S10+" has a plus), so it is accepted
    two_plain = [("Galaxy S10", "s10-2.php"), ("Galaxy S10 (Exynos)", "s10x-4.php")]
    from spectrum import updater as u
    p = db.session.scalar(db.select(Phone).where(Phone.name == "Galaxy S10 5G"))
    assert u._match_listing(p, two_plain) is None  # two equally good candidates and no label evidence: refuse to guess


def test_chip_variants_share_one_photo_but_different_phones_do_not(app):
    names = ["Galaxy S22 (Exynos)", "Galaxy S22 (Snapdragon)", "Galaxy S22 Ultra (Exynos)", "Galaxy S22 Ultra (Snapdragon)",
             "Galaxy S22", "Galaxy A54 5G"]
    updater.sync_dxomark([{**ROW, "brand": "Samsung", "model": n, "name": "Samsung " + n} for n in names])
    by = {p.name: p for p in db.session.scalars(db.select(Phone))}
    by["Galaxy S22 (Exynos)"].image_url, by["Galaxy S22 (Exynos)"].image_file = "http://g/s22.jpg", "s22.webp"
    by["Galaxy S22 Ultra (Snapdragon)"].image_url, by["Galaxy S22 Ultra (Snapdragon)"].image_file = "http://g/u.jpg", "u.webp"
    db.session.commit()
    assert updater.share_variant_photos() == 3  # S22 Snapdragon, S22 plain, S22 Ultra Exynos
    by = {p.name: p for p in db.session.scalars(db.select(Phone))}
    assert by["Galaxy S22 (Snapdragon)"].image_file == "s22.webp" and by["Galaxy S22"].image_file == "s22.webp"
    assert by["Galaxy S22 Ultra (Exynos)"].image_file == "u.webp"
    assert by["Galaxy S22 Ultra (Exynos)"].image_file != by["Galaxy S22 (Exynos)"].image_file  # Ultra is another phone
    assert by["Galaxy A54 5G"].image_file is None


def test_phone_addresses_with_a_plus_sign_are_read():
    """Regression: samsung_galaxy_s23+-12082.php was silently dropped, so every '+' phone looked missing."""
    from spectrum.importers import gsmarena

    html = ('<ul><li><a href="samsung_galaxy_s23-12083.php"><img><strong><span>Galaxy S23</span></strong></a></li>'
            '<li><a href="samsung_galaxy_s23+-12082.php"><img><strong><span>Galaxy S23+</span></strong></a></li></ul>')
    assert gsmarena.parse_listing(html) == [("Galaxy S23", "samsung_galaxy_s23-12083.php"),
                                           ("Galaxy S23+", "samsung_galaxy_s23+-12082.php")]
    assert gsmarena.pictures_path("samsung_galaxy_s23+-12082.php") == "samsung_galaxy_s23+-pictures-12082.php"


def test_label_decides_between_the_5g_and_the_4g_entry(app):
    from spectrum import updater as u

    listing = [("Redmi Note 13", "n13-1.php"), ("Redmi Note 13 4G", "n13-4g-2.php"),
               ("Galaxy A15", "a15-3.php"), ("Galaxy A15 5G", "a15-5g-4.php")]

    def phone(brand, name):
        return Phone(slug=name, brand=brand, name=name)

    assert u._match_listing(phone("Xiaomi", "Redmi Note 13 5G"), listing[:2]) == "n13-1.php"  # 5G = the plain entry
    assert u._match_listing(phone("Xiaomi", "Redmi Note 13 4G"), listing[:2]) == "n13-4g-2.php"  # exact entry wins
    assert u._match_listing(phone("Samsung", "Galaxy A15 LTE"), listing[2:]) == "a15-3.php"  # LTE = the plain entry
    assert u._match_listing(phone("Samsung", "Galaxy A15 5G"), listing[2:]) == "a15-5g-4.php"
    # the label is only used as evidence when the other label exists as a sibling entry
    assert u._match_listing(phone("Samsung", "Galaxy S10 5G"), [("Galaxy S10", "s10-1.php"), ("Galaxy S10 LTE", "s10l-2.php")]) == "s10-1.php"
    assert u._match_listing(phone("Samsung", "Galaxy S10 5G"), [("Galaxy S10", "a.php"), ("Galaxy S10 (Exynos)", "b.php")]) is None
