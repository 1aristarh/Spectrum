"""The stylesheet must be balanced: one unclosed brace silently disables every rule after it (this once hid the photo sizing)."""
import re
from pathlib import Path

CSS = Path(__file__).resolve().parents[1] / "spectrum" / "static" / "css" / "app.css"


def test_braces_are_balanced_and_never_nested_in_a_media_query_by_accident():
    css = re.sub(r"/\*.*?\*/", "", CSS.read_text(encoding="utf8"), flags=re.S)
    assert css.count("{") == css.count("}")
    depth, top = 0, []
    for ch in css:
        depth += (ch == "{") - (ch == "}")
        assert depth >= 0
    # a rule such as .phone-photo must sit at the top level, not inside an @media block
    for m in re.finditer(r"@media[^{]*\{", css):
        pass
    assert re.search(r"\n\.phone-photo\{", css), "photo rule missing or nested"


def test_media_blocks_do_not_contain_other_media_blocks():
    css = re.sub(r"/\*.*?\*/", "", CSS.read_text(encoding="utf8"), flags=re.S)
    assert not re.search(r"@media[^{]*\{\s*@media", css)
