from flask import Blueprint, abort, current_app, render_template, request

from ..extensions import db
from ..models import Phone, Post

bp = Blueprint("main", __name__)


def _query_phones():
    q = db.select(Phone)
    term = request.args.get("q", "").strip()
    brand = request.args.get("brand", "").strip()
    sort = request.args.get("sort", "newest")
    if term:
        q = q.where(Phone.name.ilike(f"%{term}%") | Phone.brand.ilike(f"%{term}%"))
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


@bp.get("/")
def home():
    posts = db.session.scalars(db.select(Post).order_by(Post.created_at.desc()).limit(3)).all()
    latest = db.session.scalars(
        db.select(Phone).order_by(Phone.release_year.desc().nulls_last(), Phone.id.desc()).limit(8)
    ).all()
    return render_template("home.html", posts=posts, latest=latest)


@bp.get("/phones")
def phones():
    """Catalog. HTMX requests with ?page=N get only the next batch of cards."""
    size = current_app.config["PAGE_SIZE"]
    page = max(request.args.get("page", 1, type=int), 1)
    rows = db.session.scalars(_query_phones().limit(size + 1).offset((page - 1) * size)).all()
    has_more = len(rows) > size
    rows = rows[:size]
    if request.headers.get("HX-Request") and page > 1 or request.args.get("partial"):
        return render_template("partials/cards.html", phones=rows, page=page, has_more=has_more)
    brands = db.session.scalars(db.select(Phone.brand).distinct().order_by(Phone.brand)).all()
    return render_template("phones.html", phones=rows, page=page, has_more=has_more, brands=brands)


@bp.get("/phones/<slug>")
def phone(slug):
    p = db.session.scalar(db.select(Phone).where(Phone.slug == slug))
    if p is None:
        abort(404)
    return render_template("phone.html", p=p)
