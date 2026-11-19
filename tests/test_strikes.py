import pytest

from spectrum import create_app, reviews, strikes
from spectrum.extensions import db
from spectrum.models import AdminLog, Phone, User
from spectrum.moderation import AllowAllChecker, ModerationError, check_text, contains_link


@pytest.fixture()
def app():
    app = create_app({"TESTING": True, "SQLALCHEMY_DATABASE_URI": "sqlite://"})
    with app.app_context():
        db.create_all()
        yield app


def mkuser(name):
    u = User(email=f"{name}@x.io", username=name)
    db.session.add(u)
    db.session.commit()
    return u


@pytest.fixture()
def phone(app):
    p = Phone(slug="a-b", brand="A", name="B")
    db.session.add(p)
    db.session.commit()
    return p


def test_link_detection():
    for s in ("see https://spam.example", "go to www.spam.io now", "buy at cheap-watches.com today"):
        assert contains_link(s)
    assert not contains_link("The battery lasts 1.5 days, 5.2 inch screen.")
    with pytest.raises(ModerationError) as e:
        check_text("visit my site spam.com for deals")
    assert e.value.kind == "link"


def test_swearing_and_links_flag_after_threshold(app, phone, tmp_path):
    u = mkuser("ann")

    def attempt(text):
        with pytest.raises(ModerationError):
            reviews.create_review(u, phone, text, {"camera": 4}, [], tmp_path, AllowAllChecker())

    attempt("what a piece of shit phone really")
    attempt("this shit is really bad overall")
    assert u.swear_count == 2 and not u.flagged
    attempt("total shit, would not buy again")
    assert u.swear_count == 3 and u.flagged and "swearing" in u.flag_note
    assert db.session.scalar(db.select(AdminLog).where(AdminLog.action == "auto_flag")).admin_id is None
    v = mkuser("bob")
    for _ in range(2):
        with pytest.raises(ModerationError):
            reviews.create_review(v, phone, "great phone, see www.spam.io for more", {"camera": 4}, [], tmp_path, AllowAllChecker())
    assert v.link_count == 2 and v.flagged and not v.is_banned  # flagged, never auto-banned


def test_plain_rudeness_is_not_a_strike(app, phone, tmp_path):
    u = mkuser("ann")
    reviews.create_review(u, phone, "Honestly an awful, lazy and disappointing phone.", {"camera": 1}, [], tmp_path, AllowAllChecker())
    assert (u.swear_count, u.link_count, u.report_count, u.flagged) == (0, 0, 0, False)


def test_reports_flag_the_author_and_have_no_rude_reason(app, phone, tmp_path):
    author = mkuser("ann")
    r = reviews.create_review(author, phone, "Fine phone, decent battery life.", {"camera": 4}, [], tmp_path, AllowAllChecker())
    others = [mkuser(f"u{i}") for i in range(3)]
    with pytest.raises(ValueError):
        strikes.report_review(others[0], r, "rude")
    with pytest.raises(ValueError):
        strikes.report_review(author, r, "spam")  # not your own review
    strikes.report_review(others[0], r, "spam")
    with pytest.raises(ValueError):
        strikes.report_review(others[0], r, "spam")  # only once per reporter
    strikes.report_review(others[1], r, "other")
    assert not author.flagged
    assert strikes.report_review(others[2], r, "swearing") is True and author.flagged and author.report_count == 3


def test_users_are_only_found_by_search_never_listed(app):
    for n in ("mila_k", "milan", "tanya"):
        mkuser(n)
    banned = mkuser("mill_bad")
    banned.is_banned = True
    db.session.commit()
    assert strikes.find_users("") == [] and strikes.find_users("m") == []  # no listing, no one-letter browsing
    assert [u.username for u in strikes.find_users("mil")] == ["mila_k", "milan"]  # banned users are hidden
    assert [u.username for u in strikes.find_users("@tan")] == ["tanya"]


def test_attention_list_only_shows_flagged_reported_or_warned(app, phone, tmp_path):
    from spectrum import admin_actions

    admin = mkuser("root")
    admin.is_admin = True
    clean, flagged, reported, warned, banned = (mkuser(n) for n in ("clean", "flag_me", "rep_me", "warn_me", "ban_me"))
    admin_actions.flag_user(admin, flagged, "watch")
    r = reviews.create_review(reported, phone, "Fine phone, decent battery life.", {"camera": 4}, [], tmp_path, AllowAllChecker())
    strikes.report_review(clean, r, "spam")
    admin_actions.warn_user(admin, warned, "be nice")
    admin_actions.ban_user(admin, banned, "spam")
    names = lambda kind: sorted(u.username for u in admin_actions.users_needing_attention(kind))
    assert names("attention") == ["flag_me", "rep_me", "warn_me"]  # no clean users, no banned ones
    assert names("flagged") == ["flag_me"] and names("reported") == ["rep_me"] and names("warned") == ["warn_me"]
    assert names("banned") == ["ban_me"]
    admin_actions.dismiss_reports(admin, reported)
    assert reported.report_count == 0 and "rep_me" not in names("attention")
    with pytest.raises(ValueError):
        admin_actions.users_needing_attention("everyone")
