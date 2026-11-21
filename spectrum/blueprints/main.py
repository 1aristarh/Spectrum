import os
from urllib.parse import quote

from flask import (Blueprint, abort, current_app, make_response, redirect, render_template, request,
                   send_from_directory, url_for)

from flask_login import current_user

from .. import strikes
from ..extensions import db
from ..i18n import LANGS, t
from ..models import Favorite, Phone, Post, Review, ReviewLike
from ..specfmt import tidy

bp = Blueprint("main", __name__)

SORTS = ("newest", "name", "repair", "camera")


def _query_phones():
    q = db.select(Phone)
    term = request.args.get("q", "").strip()
    brand = request.args.get("brand", "").strip()
    sort = request.args.get("sort", "newest")
    if term:
        for word in term.split():
            q = q.where(Phone.name.ilike(f"%{word}%") | Phone.brand.ilike(f"%{word}%"))
    if brand:
        q = q.where(Phone.brand == brand)
    if sort == "name":
        q = q.order_by(Phone.brand, Phone.name)
    elif sort == "repair":
        q = q.order_by(Phone.ifixit_score.is_(None), Phone.ifixit_score.desc())
    elif sort == "camera":
        q = q.order_by(Phone.dxo_camera.is_(None), Phone.dxo_camera.desc())
    else:
        q = q.order_by(Phone.release_year.desc().nulls_last(), Phone.id.desc())
    return q


@bp.app_context_processor
def inject():
    from flask_wtf.csrf import generate_csrf
    from markupsafe import Markup

    def csrf_input():
        return Markup('<input type="hidden" name="csrf_token" value="%s">' % generate_csrf())

    return {"t": t, "csrf_input": csrf_input}


@bp.get("/")
def home():
    posts = db.session.scalars(db.select(Post).order_by(Post.created_at.desc()).limit(3)).all()
    latest = db.session.scalars(
        db.select(Phone).order_by(Phone.release_year.desc().nulls_last(), Phone.id.desc()).limit(4)).all()
    repairable = db.session.scalars(
        db.select(Phone).where(Phone.ifixit_score.isnot(None))
        .order_by(Phone.ifixit_score.desc(), Phone.release_year.desc()).limit(4)).all()
    return render_template("home.html", posts=posts, latest=latest, repairable=repairable)


@bp.get("/phones")
def phones():
    """Catalog. HTMX asks for ?page=N and gets only the next batch of cards (infinite scroll)."""
    size = current_app.config["PAGE_SIZE"]
    page = max(request.args.get("page", 1, type=int), 1)
    rows = db.session.scalars(_query_phones().limit(size + 1).offset((page - 1) * size)).all()
    has_more = len(rows) > size
    rows = rows[:size]
    if request.headers.get("HX-Request") and page > 1:
        return render_template("partials/cards.html", phones=rows, page=page, has_more=has_more)
    brands = db.session.scalars(db.select(Phone.brand).distinct().order_by(Phone.brand)).all()
    return render_template("phones.html", phones=rows, page=page, has_more=has_more, brands=brands,
                           brand=request.args.get("brand", ""), sort=request.args.get("sort", "newest"),
                           term=request.args.get("q", ""))


def phone_context(p, tab):
    """Everything the phone page needs; also used to re-render it when a review is rejected."""
    pa = p.phonearena_url or "https://www.phonearena.com/search?term=" + quote(p.full_name)
    ctx = {"p": p, "tab": tab, "pa_url": pa, "reviews": [], "my_review": None, "is_fav": False, "liked": set(),
           "report_reasons": strikes.REPORT_REASONS, "categories": ("camera", "battery", "display", "performance", "value"),
           "form_error": None, "draft": {}}
    if tab == "reviews":
        ctx["reviews"] = db.session.scalars(
            db.select(Review).where(Review.phone_id == p.id).order_by(Review.created_at.desc())).all()
    if current_user.is_authenticated:
        ctx["is_fav"] = db.session.scalar(
            db.select(Favorite.id).where(Favorite.user_id == current_user.id, Favorite.phone_id == p.id)) is not None
        ctx["my_review"] = next((r for r in ctx["reviews"] if r.user_id == current_user.id), None)
        ctx["liked"] = set(db.session.scalars(db.select(ReviewLike.review_id).where(ReviewLike.user_id == current_user.id)))
    return ctx


@bp.get("/phones/<slug>")
def phone(slug):
    p = db.session.scalar(db.select(Phone).where(Phone.slug == slug))
    if p is None:
        abort(404)
    tab = request.args.get("tab", "specs")
    return render_template("phone.html", **phone_context(p, tab if tab in ("specs", "reviews", "sources") else "specs"))


@bp.get("/posts/<int:post_id>")
def post(post_id):
    p = db.session.get(Post, post_id)
    if p is None:
        abort(404)
    return render_template("post.html", post=p)


@bp.get("/compare")
def compare():
    slugs = [s for s in request.args.get("ids", "").split(",") if s][:3]
    ps = [x for x in (db.session.scalar(db.select(Phone).where(Phone.slug == s)) for s in slugs) if x]

    def spec(p, group, *keys):
        fields = (p.specs or {}).get(group) or {}
        return next((fields[k] for k in keys if fields.get(k)), None)

    rows = [
        ("Released", [p.release_year for p in ps]),
        ("Chipset", [spec(p, "Platform", "Chipset") for p in ps]),
        ("Display", [spec(p, "Display", "Type", "Size") for p in ps]),
        ("Battery", [tidy(spec(p, "Battery", "Type", "Capacity")) for p in ps]),
        ("Charging", [tidy(spec(p, "Battery", "Charging")) for p in ps]),
        ("Weight", [spec(p, "Body", "Weight") for p in ps]),
        (t("repair"), [f"{int(p.ifixit_score)}/10" if p.ifixit_score is not None else None for p in ps]),
        (t("camera") + " score (DXOMARK)", [p.dxo_camera for p in ps]),
        (t("display") + " score (DXOMARK)", [p.dxo_display for p in ps]),
    ]
    rows = [(label, vals) for label, vals in rows if any(v is not None for v in vals)]  # skip rows nobody has
    return render_template("compare.html", ps=ps, rows=rows)


@bp.get("/sources")
def sources():
    return render_template("sources.html")


@bp.get("/img/phone/<path:filename>")
def phone_image(filename):
    """Our cut-out copies. The file name includes a hash of the source, so it can be cached for a year."""
    from ..updater import image_dir

    return send_from_directory(image_dir(), filename, max_age=31536000)


@bp.get("/privacy")
def privacy():
    return render_template("privacy.html")


@bp.get("/donate")
def donate():
    has_qr = os.path.exists(os.path.join(current_app.static_folder, "img", "revolut-qr.png"))
    return render_template("donate.html", has_qr=has_qr, tag=os.environ.get("REVOLUT_TAG", ""))


@bp.get("/search")
def search():
    """Results for the Ctrl+K palette: phones, people (only by search, never listed) and pages."""
    q = request.args.get("q", "").strip()
    words = q.lower().split()
    phones_q = db.select(Phone)
    for w in words:
        phones_q = phones_q.where(Phone.name.ilike(f"%{w}%") | Phone.brand.ilike(f"%{w}%"))
    phones_q = phones_q.order_by(Phone.release_year.desc().nulls_last(), Phone.id.desc()).limit(6 if words else 4)
    found = db.session.scalars(phones_q).all()
    people = strikes.find_users(q)
    pages = [("main.home", "home"), ("main.phones", "phones"), ("main.compare", "compare"),
             ("main.sources", "sources"), ("main.donate", "donate")]
    pages = [(ep, key) for ep, key in pages if not words or all(w in t(key).lower() for w in words)]
    return render_template("partials/search.html", q=q, found=found, people=people, pages=pages[: 3 if words else 5])


@bp.get("/lang/<code>")
def set_lang(code):
    resp = make_response(redirect(request.referrer or url_for("main.home")))
    if code in LANGS:
        resp.set_cookie("lang", code, max_age=60 * 60 * 24 * 365, samesite="Lax")
    return resp
