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

    out = updater.run_update({"dxomark": lambda: [ROW], "wikidata": broken, "ifixit": lambda: (0, 0)})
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
