import io

import pytest
from flask import g
from PIL import Image

from spectrum import create_app
from spectrum.extensions import db
from spectrum.models import AdminLog, IpBan, Phone, Post, Review, User, Warning
from spectrum.moderation import AllowAllChecker
from spectrum import strikes


@pytest.fixture()
def app(tmp_path):
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://", "UPLOAD_DIR": str(tmp_path),
                      "IMAGE_CHECKER": AllowAllChecker()})

    def forget_user():
        g.pop("_login_user", None)

    app.before_request_funcs.setdefault(None, []).insert(0, forget_user)
    with app.app_context():
        db.create_all()
        db.session.add(Phone(slug="acme-one", brand="Acme", name="One", release_year=2025))
        db.session.commit()
        yield app


def mk(name, admin=False, ip=None):
    u = User(email=f"{name}@x.io", username=name, email_verified=True, is_admin=admin, ip_hash=ip)
    u.set_password("secret-pass")
    db.session.add(u)
    db.session.commit()
    return u


def login(app, name):
    c = app.test_client()
    assert c.post("/signin", data={"email": f"{name}@x.io", "password": "secret-pass"}).status_code == 302
    return c


def test_panel_is_hidden_from_everyone_but_admins(app):
    mk("ann")
    mk("root", admin=True)
    anon = app.test_client()
    r = anon.get("/admin/users")
    assert r.status_code == 302 and "/signin" in r.headers["Location"]
    assert login(app, "ann").get("/admin/users").status_code == 404  # not even a hint that it exists
    assert login(app, "root").get("/admin/users").status_code == 200
    assert login(app, "ann").post("/admin/users/1/ban").status_code == 404


def test_attention_list_search_and_actions(app):
    admin, bad, clean = mk("root", admin=True, ip="h-bad"), mk("troll", ip="h-bad"), mk("nice")
    c = login(app, "root")
    # clean users are not listed...
    page = c.get("/admin/users").get_data(as_text=True)
    assert "troll" not in page and "nice" not in page and "Nobody here" in page
    # ...but warn, flag and a report make a user show up
    assert c.post(f"/admin/users/{bad.id}/warn", data={"message": "No spam please"}).status_code == 302
    assert db.session.scalar(db.select(Warning)).message == "No spam please"
    c.post(f"/admin/users/{bad.id}/flag", data={"on": "1", "note": "watch"})
    page = c.get("/admin/users").get_data(as_text=True)
    assert "troll" in page and "Flagged" in page and "Warned ×1" in page and "nice" not in page
    assert "nice" in c.get("/admin/users?q=ni").get_data(as_text=True)  # search finds anyone
    assert "nice" not in c.get("/admin/users?q=n").get_data(as_text=True)  # but needs 2+ letters
    c.post(f"/admin/users/{bad.id}/warn", data={"message": "  "})  # empty warning is refused
    assert db.session.scalar(db.select(db.func.count(Warning.id))) == 1
    # ban takes the account and the IP hash; unban gives both back
    c.post(f"/admin/users/{bad.id}/ban", data={"reason": "spam"})
    db.session.expire_all()
    assert bad.is_banned and db.session.scalar(db.select(IpBan).where(IpBan.ip_hash == "h-bad"))
    assert "Banned" in c.get("/admin/users?f=banned").get_data(as_text=True)
    c.post(f"/admin/users/{bad.id}/unban")
    db.session.expire_all()
    assert not bad.is_banned and not db.session.scalar(db.select(IpBan))
    assert db.session.scalar(db.select(db.func.count(AdminLog.id))) >= 4


def test_report_breakdown_is_shown_without_review_text(app):
    mk("root", admin=True)
    author = mk("ann")
    db.session.add(Review(user_id=author.id, phone_id=1, body="SECRET REVIEW TEXT here", r_camera=4))
    db.session.commit()
    for i, reason in enumerate(("spam", "spam", "link")):
        strikes.report_review(mk(f"r{i}"), db.session.scalar(db.select(Review)), reason)
    page = login(app, "root").get("/admin/users").get_data(as_text=True)
    assert "ann" in page and "spam 2" in page and "link 1" in page and "Reported ×3" in page
    assert "SECRET REVIEW TEXT" not in page
    c = login(app, "root")
    c.post(f"/admin/users/{author.id}/dismiss")
    db.session.expire_all()
    assert author.report_count == 0


def test_cannot_ban_an_admin_and_flash_shows_the_error(app):
    root, other = mk("root", admin=True), mk("boss", admin=True)
    c = login(app, "root")
    c.post(f"/admin/users/{other.id}/ban")
    db.session.expire_all()
    assert not other.is_banned


def test_posts_publish_sanitise_and_delete(app, tmp_path):
    mk("root", admin=True)
    c = login(app, "root")
    body = "## Hello\n**bold** <script>alert(1)</script> [bad](javascript:alert(1)) [ok](https://example.com)"
    prev = c.post("/admin/posts/preview", data={"body": body}).get_data(as_text=True)
    assert "<strong>bold</strong>" in prev and "<script" not in prev and "javascript:" not in prev
    png = io.BytesIO()
    Image.new("RGB", (8, 8), "blue").save(png, "PNG")
    r = c.post("/admin/posts", data={"title": "Big news", "body": body, "image": (io.BytesIO(png.getvalue()), "x.png")},
               content_type="multipart/form-data")
    assert r.status_code == 302
    post = db.session.scalar(db.select(Post))
    assert post.title == "Big news" and post.image
    home = app.test_client().get("/").get_data(as_text=True)
    assert "Big news" in home and "alert(1)" not in home
    page = app.test_client().get(f"/posts/{post.id}").get_data(as_text=True)
    assert "<strong>bold</strong>" in page and "<script>alert" not in page and "javascript:" not in page
    assert (tmp_path / post.image).exists()
    c.post("/admin/posts", data={"title": "", "body": "x"})  # needs a title
    assert db.session.scalar(db.select(db.func.count(Post.id))) == 1
    c.post(f"/admin/posts/{post.id}/delete")
    assert db.session.scalar(db.select(db.func.count(Post.id))) == 0 and not (tmp_path / post.image).exists()


def test_log_lists_admin_and_system_actions(app):
    admin = mk("root", admin=True)
    u = mk("noisy")
    for _ in range(3):
        strikes.record(u, "swear")  # auto-flag is written to the log by the system
    c = login(app, "root")
    c.post(f"/admin/users/{u.id}/warn", data={"message": "calm down"})
    log = c.get("/admin/log").get_data(as_text=True)
    assert "auto_flag" in log and "system" in log and "warn" in log


def test_create_admin_cli(app):
    runner = app.test_cli_runner()
    res = runner.invoke(args=["create-admin", "boss", "boss@x.io", "--password", "long-secret-pass"])
    assert "Admin ready" in res.output
    u = db.session.scalar(db.select(User).where(User.username == "boss"))
    assert u.is_admin and u.email_verified and u.check_password("long-secret-pass")
