"""Display clean-up for scraped spec text."""
import re

_PREFIX = re.compile(r"^\s*Market[- ]dependent versions\s*:?[\s;·•]*", re.I)
_SPLIT = re.compile(r"\s*[;\n•·]\s*")


def tidy(value):
    """GSMArena lists regional variants as '<br>·'-separated lines under a
    'Market-dependent versions:' header, which scrapes to 'Market-dependent versions:; · Li-Po ...'.
    Drop the header and the stray bullets and join the variants with '; '."""
    if value is None:
        return None
    text = _PREFIX.sub("", str(value))
    parts = [p for p in _SPLIT.split(text) if p]
    return "; ".join(parts) or None
