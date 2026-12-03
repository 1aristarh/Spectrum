import io
import re
from urllib.parse import urlparse

import pytest
from flask import g
from PIL import Image

from spectrum import create_app
from spectrum.extensions import db
from spectrum.models import Favorite, Phone, Review, User, Warning
from spectrum.moderation import AllowAllChecker


@pytest.fixture()
def app(tmp_path):
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://", "UPLOAD_DIR": str(tmp_path),
                      "IMAGE_CHECKER": AllowAllChecker()})
    # the test keeps one app context open, so flask.g would leak the logged-in user between requests/clients
    def forget_user():
        g.pop("_login_user", None)  # returns nothing: a returned value would be treated as the response

    app.before_request_funcs.setdefault(None, []).insert(0, forget_user)
    with app.app_context():
        db.create_all()
        db.session.add(Phone(slug="acme-one", brand="Acme", name="One", release_year=2025))
        db.session.commit()
        yield app


def png():
    b = io.BytesIO()
    Image.new("RGB", (8, 8), "red").save(b, "PNG")
    return b.getvalue()


def last_code(app):
    return re.search(r"\b(\d{6})\b", app.config["MAIL_OUTBOX"][-1]["body"]).group(1)


def signup(client, name="ann", email="ann@x.io", password="secret-pass"):
    return client.post("/signup", data={"username": name, "email": email, "password": password})


def make_user(app, name, verified=True, admin=False):
    u = User(email=f"{name}@x.io", username=name, email_verified=verified, is_admin=admin)
    u.set_password("secret-pass")
    db.session.add(u)
    db.session.commit()
    return u


def login(client, name):
    r = client.post("/signin", data={"email": f"{name}@x.io", "password": "secret-pass"})
    assert r.status_code == 302
    return r


def test_signup_validates_input(app):
    c = app.test_client()
    html = signup(c, name="x", email="nope", password="short").get_data(as_text=True)
    assert "Username must be" in html and "valid email" in html and "at least 8" in html
    assert db.session.scalar(db.select(db.func.count(User.id))) == 0


def test_signup_verify_flow_logs_in(app):
    c = app.test_client()
    r = signup(c)
    assert r.status_code == 302 and r.headers["Location"].endswith("/verify")
    assert "Your Spectrum code" in app.config["MAIL_OUTBOX"][-1]["subject"]
    bad = c.post("/verify", data={"code": "000000"})
    assert "wrong or expired" in bad.get_data(as_text=True)
    ok = c.post("/verify", data={"code": last_code(app)})
    assert ok.status_code == 302
    assert db.session.scalar(db.select(User)).email_verified is True
    assert "ann" in c.get("/").get_data(as_text=True)  # signed in: name shown in the top bar


def test_code_is_single_use_and_attempts_are_limited(app):
    c = app.test_client()
    signup(c)
    code = last_code(app)
    for _ in range(5):
        c.post("/verify", data={"code": "111111" if code != "111111" else "222222"})
    assert "wrong or expired" in c.post("/verify", data={"code": code}).get_data(as_text=True)  # burned after 5 misses


def test_duplicate_and_unverified_reuse(app):
    c = app.test_client()
    signup(c)
    c2 = app.test_client()
    assert signup(c2, name="ann", email="other@x.io").status_code == 200  # username taken, form shown again
    make_user(app, "bob")
    assert "already exists" in signup(app.test_client(), name="bobby", email="bob@x.io").get_data(as_text=True)


def test_signin_errors_are_generic_and_unverified_goes_to_verify(app):
    c = app.test_client()
    make_user(app, "bob")
    a = c.post("/signin", data={"email": "bob@x.io", "password": "wrong-pass1"}).get_data(as_text=True)
    b = c.post("/signin", data={"email": "ghost@x.io", "password": "wrong-pass1"}).get_data(as_text=True)
    assert "Wrong email or password" in a and "Wrong email or password" in b
    make_user(app, "carl", verified=False)
    r = c.post("/signin", data={"email": "carl@x.io", "password": "secret-pass"})
    assert r.headers["Location"].endswith("/verify")


def test_signin_next_cannot_leave_the_site(app):
    make_user(app, "bob")
    for evil in ("https://evil.example", "//evil.example", "/\\evil"):
        c = app.test_client()
        r = c.post("/signin", data={"email": "bob@x.io", "password": "secret-pass", "next": evil})
        assert urlparse(r.headers["Location"]).netloc in ("", "localhost") and "evil" not in r.headers["Location"]
    c = app.test_client()
    r = c.post("/signin", data={"email": "bob@x.io", "password": "secret-pass", "next": "/phones"})
    assert r.headers["Location"].endswith("/phones")


def test_banned_user_is_locked_out(app):
    u = make_user(app, "bob")
    u.is_banned = True
    db.session.commit()
    assert app.test_client().post("/signin", data={"email": "bob@x.io", "password": "secret-pass"}).status_code == 403


def test_password_reset(app):
    make_user(app, "bob")
    c = app.test_client()
    page = c.post("/forgot", data={"email": "ghost@x.io"}).get_data(as_text=True)
    assert "If an account exists" in page and not app.config.get("MAIL_OUTBOX")  # no hint whether it exists
    c.post("/forgot", data={"email": "bob@x.io"})
    assert "wrong or expired" in c.post("/reset", data={"code": "123456", "password": "brand-new-pass"}).get_data(as_text=True)
    assert c.post("/reset", data={"code": last_code(app), "password": "brand-new-pass"}).status_code == 302
    assert c.post("/signin", data={"email": "bob@x.io", "password": "brand-new-pass"}).status_code == 302


def test_review_flow_with_photo_like_reply_edit_delete(app):
    make_user(app, "ann")
    make_user(app, "bob")
    a, b = app.test_client(), app.test_client()
    login(a, "ann")
    login(b, "bob")
    form = {"body": "Great screen and a battery that lasts two days.", "r_camera": "5", "r_battery": "4",
            "images": (io.BytesIO(png()), "p.png")}
    assert a.post("/phones/acme-one/reviews", data=form, content_type="multipart/form-data").status_code == 302
    page = a.get("/phones/acme-one?tab=reviews").get_data(as_text=True)
    assert "Great screen" in page and "/uploads/" in page
    rid = db.session.scalar(db.select(Review.id))
    assert b.post(f"/reviews/{rid}/like").status_code == 302 and len(db.session.get(Review, rid).likes) == 1
    a.post(f"/reviews/{rid}/like")  # liking your own review is refused, count unchanged
    assert len(db.session.get(Review, rid).likes) == 1
    b.post(f"/reviews/{rid}/reply", data={"body": "Same here!"})
    assert "Same here!" in b.get("/phones/acme-one?tab=reviews").get_data(as_text=True)
    a.post(f"/reviews/{rid}/edit", data={"body": "Updated: still great after a month.", "r_camera": "3"})
    assert db.session.get(Review, rid).r_camera == 3
    b.post(f"/reviews/{rid}/delete")  # not the owner
    assert db.session.get(Review, rid) is not None
    a.post(f"/reviews/{rid}/delete")
    assert db.session.get(Review, rid) is None


def test_rejected_review_keeps_the_draft_and_counts_a_strike(app):
    u = make_user(app, "ann")
    c = app.test_client()
    login(c, "ann")
    r = c.post("/phones/acme-one/reviews", data={"body": "great phone, see www.spam.io", "r_camera": "5"})
    assert r.status_code == 422
    html = r.get_data(as_text=True)
    assert "Links are not allowed" in html and "see www.spam.io" in html  # draft is kept
    assert db.session.get(User, u.id).link_count == 1


def test_unverified_user_cannot_review(app):
    make_user(app, "ann", verified=False)
    c = app.test_client()
    c.post("/signin", data={"email": "ann@x.io", "password": "secret-pass"})
    assert c.post("/phones/acme-one/reviews", data={"body": "Great phone, loved it.", "r_camera": "5"}).status_code in (302, 401, 403)
    assert db.session.scalar(db.select(db.func.count(Review.id))) == 0


def test_three_reports_flag_the_author(app):
    author = make_user(app, "ann")
    a = app.test_client()
    login(a, "ann")
    a.post("/phones/acme-one/reviews", data={"body": "Fine phone, decent battery life.", "r_camera": "4"})
    rid = db.session.scalar(db.select(Review.id))
    for name, reason in (("u1", "spam"), ("u2", "other"), ("u3", "swearing")):
        make_user(app, name)
        c = app.test_client()
        login(c, name)
        c.post(f"/reviews/{rid}/report", data={"reason": reason})
    db.session.expire_all()
    assert db.session.get(User, author.id).flagged is True
    c = app.test_client()
    login(c, "u1")
    c.post(f"/reviews/{rid}/report", data={"reason": "rude"})  # no such reason
    assert db.session.get(User, author.id).report_count == 3


def test_favorites_profile_and_warnings(app):
    u = make_user(app, "ann")
    c = app.test_client()
    login(c, "ann")
    c.post("/phones/acme-one/favorite")
    assert db.session.scalar(db.select(db.func.count(Favorite.id))) == 1
    assert "Acme One" in c.get("/me").get_data(as_text=True)
    c.post("/phones/acme-one/favorite")
    assert db.session.scalar(db.select(db.func.count(Favorite.id))) == 0
    db.session.add(Warning(user_id=u.id, message="Please keep reviews on topic."))
    db.session.commit()
    assert "Please keep reviews on topic." in c.get("/").get_data(as_text=True)
    c.post("/me/warnings/seen")
    assert "Please keep reviews on topic." not in c.get("/").get_data(as_text=True)


def test_user_pages_and_search(app):
    make_user(app, "mila_k")
    b = make_user(app, "mill_bad")
    b.is_banned = True
    db.session.commit()
    c = app.test_client()
    assert c.get("/u/mila_k").status_code == 200
    assert c.get("/u/mill_bad").status_code == 404 and c.get("/u/ghost").status_code == 404
    found = c.get("/search?q=mil").get_data(as_text=True)
    assert "mila_k" in found and "mill_bad" not in found
    assert "mila_k" not in c.get("/search").get_data(as_text=True)  # never listed
    assert "mila_k" not in c.get("/search?q=m").get_data(as_text=True)


def test_login_required_pages_redirect(app):
    c = app.test_client()
    assert c.get("/me").status_code == 302 and "/signin" in c.get("/me").headers["Location"]
    assert c.post("/phones/acme-one/reviews", data={"body": "x" * 20}).status_code == 302


def test_cancelled_google_sign_in_returns_to_sign_in_page():
    from spectrum import create_app

    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://", "GOOGLE_CLIENT_ID": "x", "GOOGLE_CLIENT_SECRET": "y"})
    with app.app_context():
        from spectrum.extensions import db

        db.create_all()
        response = app.test_client().get("/auth/google/callback?error=access_denied&state=z")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/signin")
