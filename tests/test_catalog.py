import pytest

from spectrum import create_app
from spectrum.extensions import db
from spectrum.models import Phone


@pytest.fixture()
def client():
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://", "PAGE_SIZE": 5})
    with app.app_context():
        db.create_all()
        for i in range(12):
            db.session.add(Phone(slug=f"acme-{i}", brand="Acme", name=f"Model {i}", release_year=2020 + i % 5))
        db.session.add(Phone(slug="acme-fix", brand="Acme", name="Fixable", ifixit_score=9))
        db.session.commit()
        yield app.test_client()


def test_home(client):
    assert client.get("/").status_code == 200


def test_catalog_first_page_has_more(client):
    html = client.get("/phones").get_data(as_text=True)
    assert "hx-trigger=\"revealed\"" in html


def test_htmx_next_page_is_partial(client):
    html = client.get("/phones?page=2", headers={"HX-Request": "true"}).get_data(as_text=True)
    assert "<html" not in html and "Acme" in html


def test_last_page_has_no_sentinel(client):
    html = client.get("/phones?page=3", headers={"HX-Request": "true"}).get_data(as_text=True)
    assert "revealed" not in html


def test_search_and_phone_page(client):
    assert "Fixable" in client.get("/phones?q=fixa").get_data(as_text=True)
    page = client.get("/phones/acme-fix").get_data(as_text=True)
    assert "9/10" in page and "Camera" not in page and "new" not in page  # missing scores are simply not shown
    bare = client.get("/phones/acme-1").get_data(as_text=True)
    assert "Repairability" not in bare and "🔧" not in bare
    assert client.get("/phones/nope").status_code == 404
