"""Front-page posts written by the admin in Markdown. Output is always sanitised before it is shown."""
from pathlib import Path

import markdown
import nh3

from . import moderation
from .extensions import db
from .models import AdminLog, Post

ALLOWED_TAGS = {"p", "h2", "h3", "strong", "em", "ul", "ol", "li", "a", "br", "code", "blockquote"}


def render_md(text):
    """Markdown -> safe HTML: only a few tags, only http(s)/mailto links, no scripts or event handlers."""
    html = markdown.markdown(text or "")
    return nh3.clean(html, tags=ALLOWED_TAGS, attributes={"a": {"href"}}, url_schemes={"http", "https", "mailto"})


def create_post(admin, title, body_md, image_file, upload_dir, checker):
    if not admin.is_admin:
        raise PermissionError("admin only")
    title, body_md = (title or "").strip(), (body_md or "").strip()
    if not title or not body_md:
        raise moderation.ModerationError("A post needs a title and some text.")
    if len(title) > 200 or len(body_md) > 20000:
        raise moderation.ModerationError("That post is too long.")
    names = moderation.save_images([image_file] if image_file else [], upload_dir, checker)
    post = Post(title=title, body_md=body_md, image=names[0] if names else None)
    db.session.add(post)
    db.session.add(AdminLog(admin_id=admin.id, action="post", detail=title[:200]))
    db.session.commit()
    return post


def delete_post(admin, post, upload_dir):
    if not admin.is_admin:
        raise PermissionError("admin only")
    if post.image:
        Path(upload_dir, post.image).unlink(missing_ok=True)
    db.session.add(AdminLog(admin_id=admin.id, action="delete_post", detail=post.title[:200]))
    db.session.delete(post)
    db.session.commit()
