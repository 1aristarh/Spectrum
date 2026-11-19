"""Every irreversible action must ask first. If you add a new one, list its endpoint here."""
import re
from pathlib import Path

IRREVERSIBLE = {
    "admin.ban": "Ban", "admin.dismiss": "Dismiss reports", "admin.warn": "Send warning",
    "admin.post_delete": "Delete post", "community.delete": "Delete review", "community.report": "Send report",
}
TEMPLATES = Path(__file__).resolve().parents[1] / "spectrum" / "templates"


def form_tags():
    for path in TEMPLATES.rglob("*.html"):
        for tag in re.findall(r"<form\b[^>]*>", path.read_text(encoding="utf8"), re.S):
            yield path.name, tag


def test_every_irreversible_form_has_a_confirmation():
    found = set()
    for name, tag in form_tags():
        m = re.search(r"url_for\('([\w.]+)'", tag)
        if m and m.group(1) in IRREVERSIBLE:
            found.add(m.group(1))
            assert "data-confirm=" in tag and "data-confirm-ok=" in tag, f"{name}: {m.group(1)} has no confirmation"
    assert found == set(IRREVERSIBLE), f"forms not found for: {set(IRREVERSIBLE) - found}"


def test_destructive_ones_use_the_danger_style_and_no_native_confirm_is_left():
    for name, tag in form_tags():
        m = re.search(r"url_for\('([\w.]+)'", tag)
        if m and m.group(1) in {"admin.ban", "admin.post_delete", "community.delete"}:
            assert "data-danger" in tag, f"{name}: {m.group(1)} should look dangerous"
    for path in TEMPLATES.rglob("*.html"):
        assert "confirm(" not in path.read_text(encoding="utf8"), f"{path.name} still uses the native confirm()"
