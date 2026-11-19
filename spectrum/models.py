from datetime import datetime, timezone

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db


def utcnow():
    return datetime.now(timezone.utc)


class Phone(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(120), unique=True, nullable=False, index=True)
    wikidata_id = db.Column(db.String(20), unique=True)  # e.g. Q123456
    brand = db.Column(db.String(60), nullable=False, index=True)
    name = db.Column(db.String(120), nullable=False)
    release_year = db.Column(db.Integer, index=True)
    image_url = db.Column(db.String(500))  # source picture (DXOMARK)
    image_file = db.Column(db.String(120))  # our cut-out copy on disk (transparent background)
    specs = db.Column(db.JSON, default=dict)  # flexible spec fields, grouped
    # scores from other sources; NULL means "no score" (shown as "new")
    ifixit_score = db.Column(db.Float)
    dxo_camera = db.Column(db.Integer)
    dxo_display = db.Column(db.Integer)
    dxo_selfie = db.Column(db.Integer)
    ifixit_checked_at = db.Column(db.DateTime)  # last time we asked iFixit (also when no score)
    admin_score = db.Column(db.Float)  # the admin's personal score
    ifixit_url = db.Column(db.String(300))
    dxo_url = db.Column(db.String(300))
    gsmarena_url = db.Column(db.String(300))
    gsmarena_checked_at = db.Column(db.DateTime)
    gsm_photo_checked_at = db.Column(db.DateTime)  # last time we looked for a GSMArena press photo
    phonearena_url = db.Column(db.String(300))  # outbound link for 360 view
    updated_at = db.Column(db.DateTime, default=utcnow, onupdate=utcnow)

    reviews = db.relationship("Review", back_populates="phone", cascade="all, delete-orphan")

    @property
    def full_name(self):
        return self.name if self.name.lower().startswith(self.brand.lower()) else f"{self.brand} {self.name}"


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(200), unique=True, nullable=False)
    username = db.Column(db.String(40), unique=True, nullable=False)
    password_hash = db.Column(db.String(300))  # NULL for Google-only accounts
    google_sub = db.Column(db.String(60), unique=True)
    avatar = db.Column(db.String(200))
    email_verified = db.Column(db.Boolean, default=False)
    is_admin = db.Column(db.Boolean, default=False)
    is_banned = db.Column(db.Boolean, default=False)
    flagged = db.Column(db.Boolean, default=False)
    flag_note = db.Column(db.Text)
    ip_hash = db.Column(db.String(64))  # salted hash, never the raw IP
    swear_count = db.Column(db.Integer, default=0, nullable=False)  # blocked swearing attempts
    link_count = db.Column(db.Integer, default=0, nullable=False)  # blocked link attempts
    report_count = db.Column(db.Integer, default=0, nullable=False)  # reports received on their reviews
    created_at = db.Column(db.DateTime, default=utcnow)

    reviews = db.relationship("Review", back_populates="user", cascade="all, delete-orphan")
    favorites = db.relationship("Favorite", back_populates="user", cascade="all, delete-orphan")
    warnings = db.relationship("Warning", back_populates="user", cascade="all, delete-orphan")

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return bool(self.password_hash) and check_password_hash(self.password_hash, password)


class Favorite(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.ForeignKey("user.id"), nullable=False)
    phone_id = db.Column(db.ForeignKey("phone.id"), nullable=False)
    user = db.relationship("User", back_populates="favorites")
    __table_args__ = (db.UniqueConstraint("user_id", "phone_id"),)


class Review(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.ForeignKey("user.id"), nullable=False)
    phone_id = db.Column(db.ForeignKey("phone.id"), nullable=False, index=True)
    body = db.Column(db.Text, nullable=False)
    r_camera = db.Column(db.Integer)  # 1-5 per category
    r_battery = db.Column(db.Integer)
    r_display = db.Column(db.Integer)
    r_performance = db.Column(db.Integer)
    r_value = db.Column(db.Integer)
    created_at = db.Column(db.DateTime, default=utcnow)

    user = db.relationship("User", back_populates="reviews")
    phone = db.relationship("Phone", back_populates="reviews")
    images = db.relationship("ReviewImage", cascade="all, delete-orphan")
    likes = db.relationship("ReviewLike", cascade="all, delete-orphan")
    replies = db.relationship("ReviewReply", cascade="all, delete-orphan")
    __table_args__ = (db.UniqueConstraint("user_id", "phone_id"),)  # one review per phone


class ReviewImage(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    review_id = db.Column(db.ForeignKey("review.id"), nullable=False)
    filename = db.Column(db.String(200), nullable=False)


class ReviewLike(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    review_id = db.Column(db.ForeignKey("review.id"), nullable=False)
    user_id = db.Column(db.ForeignKey("user.id"), nullable=False)
    __table_args__ = (db.UniqueConstraint("review_id", "user_id"),)


class ReviewReply(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    review_id = db.Column(db.ForeignKey("review.id"), nullable=False)
    user_id = db.Column(db.ForeignKey("user.id"), nullable=False)
    body = db.Column(db.Text, nullable=False)
    created_at = db.Column(db.DateTime, default=utcnow)
    user = db.relationship("User")


class Report(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    review_id = db.Column(db.ForeignKey("review.id"), nullable=False)
    reporter_id = db.Column(db.ForeignKey("user.id"), nullable=False)
    reason = db.Column(db.String(20), nullable=False)  # spam / swearing / link / other (no "rude")
    resolved = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=utcnow)
    __table_args__ = (db.UniqueConstraint("review_id", "reporter_id"),)


class Warning(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.ForeignKey("user.id"), nullable=False)
    message = db.Column(db.Text, nullable=False)
    seen = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=utcnow)
    user = db.relationship("User", back_populates="warnings")


class IpBan(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    ip_hash = db.Column(db.String(64), unique=True, nullable=False)
    reason = db.Column(db.String(300))
    created_at = db.Column(db.DateTime, default=utcnow)


class Post(db.Model):
    """Front-page announcement written by the admin (Markdown)."""

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    body_md = db.Column(db.Text, nullable=False)
    image = db.Column(db.String(200))
    created_at = db.Column(db.DateTime, default=utcnow, index=True)


class AdminLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    admin_id = db.Column(db.ForeignKey("user.id"))
    action = db.Column(db.String(60), nullable=False)
    detail = db.Column(db.String(300))
    created_at = db.Column(db.DateTime, default=utcnow)


class EmailCode(db.Model):
    """Short-lived 6-digit code for email confirmation and password reset (only a hash is stored)."""

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.ForeignKey("user.id"), nullable=False, index=True)
    purpose = db.Column(db.String(10), nullable=False)  # "verify" or "reset"
    code_hash = db.Column(db.String(64), nullable=False)
    expires_at = db.Column(db.DateTime, nullable=False)
    attempts = db.Column(db.Integer, default=0, nullable=False)
