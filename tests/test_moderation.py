import io

import pytest
from PIL import Image

from spectrum import admin_actions, create_app, reviews, security
from spectrum.extensions import db
from spectrum.models import AdminLog, IpBan, Phone, Review, User
from spectrum.moderation import AllowAllChecker, ModerationError, UnavailableChecker, check_text


@pytest.fixture()
def app():
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://"})
    with app.app_context():
        db.create_all()
        yield app


class Upload:
    def __init__(self, data, name="a.png"):
        self._d, self.filename = data, name

    def read(self):
        return self._d


def png(size=(10, 10), color="red"):
    b = io.BytesIO()
    Image.new("RGB", size, color).save(b, "PNG")
    return b.getvalue()


def mkuser(name, admin=False, ip_hash=None):
    u = User(email=f"{name}@x.io", username=name, is_admin=admin, ip_hash=ip_hash)
    db.session.add(u)
    db.session.commit()
    return u


@pytest.fixture()
def phone(app):
    p = Phone(slug="a-b", brand="A", name="B")
    db.session.add(p)
    db.session.commit()
    return p


def test_text_rules():
    assert check_text("This phone is great, battery lasts two days.")
    for bad in ("short", "x" * 5000, "this is some shit phone honestly"):
        with pytest.raises(ModerationError):
            check_text(bad)


def test_review_one_per_phone_and_rating_range(app, phone, tmp_path):
    u = mkuser("ann")
    body = "Solid phone with a great screen and camera."
    reviews.create_review(u, phone, body, {"camera": "5", "battery": 4}, [], tmp_path, AllowAllChecker())
    with pytest.raises(ModerationError, match="already"):
        reviews.create_review(u, phone, body, {"camera": 3}, [], tmp_path, AllowAllChecker())
    v = mkuser("bob")
    with pytest.raises(ModerationError):
        reviews.create_review(v, phone, body, {"camera": 9}, [], tmp_path, AllowAllChecker())
    with pytest.raises(ModerationError, match="at least one"):
        reviews.create_review(v, phone, body, {}, [], tmp_path, AllowAllChecker())


def test_images_limits_and_strip(app, phone, tmp_path):
    u = mkuser("ann")
    body = "Solid phone with a great screen and camera."
    four = [Upload(png()) for _ in range(4)]
    with pytest.raises(ModerationError, match="at most 3"):
        reviews.create_review(u, phone, body, {"camera": 5}, four, tmp_path, AllowAllChecker())
    with pytest.raises(ModerationError, match="2 MB"):
        reviews.create_review(u, phone, body, {"camera": 5}, [Upload(b"0" * (2 * 1024 * 1024 + 1))], tmp_path, AllowAllChecker())
    with pytest.raises(ModerationError, match="not a valid image"):
        reviews.create_review(u, phone, body, {"camera": 5}, [Upload(b"not an image")], tmp_path, AllowAllChecker())
    assert not list(tmp_path.iterdir()) and db.session.scalar(db.select(db.func.count(Review.id))) == 0
    r = reviews.create_review(u, phone, body, {"camera": 5}, [Upload(png()), Upload(png(color="blue"))], tmp_path, AllowAllChecker())
    assert len(r.images) == 2 and len(list(tmp_path.iterdir())) == 2


def test_unsafe_or_unavailable_checker_blocks_upload(app, phone, tmp_path):
    class Reject:
        def is_safe(self, image):
            return False

    u = mkuser("ann")
    body = "Solid phone with a great screen and camera."
    for checker in (Reject(), UnavailableChecker()):
        with pytest.raises(ModerationError):
            reviews.create_review(u, phone, body, {"camera": 5}, [Upload(png())], tmp_path, checker)
    assert not list(tmp_path.iterdir())


def test_delete_review_removes_files_and_checks_owner(app, phone, tmp_path):
    u, other = mkuser("ann"), mkuser("bob")
    r = reviews.create_review(u, phone, "Solid phone with a great screen.", {"camera": 5}, [Upload(png())], tmp_path, AllowAllChecker())
    with pytest.raises(ModerationError):
        reviews.delete_review(other, r, tmp_path)
    reviews.delete_review(u, r, tmp_path)
    assert not list(tmp_path.iterdir())


def test_admin_ban_blocks_account_and_ip(app):
    admin = mkuser("root", admin=True)
    ip = security.hash_ip("203.0.113.9")
    bad = mkuser("troll", ip_hash=ip)
    admin_actions.ban_user(admin, bad, "spam")
    assert bad.is_banned and security.is_ip_banned(ip)
    c = app.test_client()
    assert c.get("/", environ_base={"REMOTE_ADDR": "203.0.113.9"}).status_code == 403
    assert c.get("/", environ_base={"REMOTE_ADDR": "198.51.100.1"}).status_code == 200
    admin_actions.unban_user(admin, bad)
    assert c.get("/", environ_base={"REMOTE_ADDR": "203.0.113.9"}).status_code == 200
    assert db.session.scalar(db.select(db.func.count(AdminLog.id))) == 2


def test_only_admins_can_moderate_and_ip_is_not_stored_raw(app):
    user, other = mkuser("ann"), mkuser("bob")
    with pytest.raises(PermissionError):
        admin_actions.warn_user(user, other, "x")
    admin = mkuser("root", admin=True)
    with pytest.raises(ValueError):
        admin_actions.ban_user(admin, admin)
    admin_actions.ban_ip_hash(admin, security.hash_ip("1.2.3.4"), "test")
    assert "1.2.3.4" not in db.session.scalar(db.select(IpBan.ip_hash))
    admin_actions.warn_user(admin, other, "be nice")
    admin_actions.flag_user(admin, other, "watch")
    assert other.warnings[0].message == "be nice" and other.flagged
