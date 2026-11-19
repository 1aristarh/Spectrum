"""One way to compare phone names across sources."""
import re


def norm(s):
    """Lowercase letters and digits only, but keep '+' (as 'plus'): 'Galaxy S23+' must not equal 'Galaxy S23'."""
    return re.sub(r"[^a-z0-9]", "", (s or "").lower().replace("+", "plus"))
