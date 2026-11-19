"""Text and image checks for reviews."""
import io
import os
import re
import secrets
from pathlib import Path

from better_profanity import profanity
from PIL import Image, UnidentifiedImageError

MAX_IMAGES = 3
MAX_IMAGE_BYTES = 2 * 1024 * 1024
ALLOWED_FORMATS = {"JPEG": "jpg", "PNG": "png", "WEBP": "webp"}
MAX_PIXELS = 25_000_000  # guards against decompression bombs

profanity.load_censor_words()  # default English list ...
profanity.add_censor_words([  # ... plus our Bulgarian one
    w.strip() for w in (Path(__file__).parent / "data" / "badwords_bg.txt").read_text(encoding="utf8").splitlines()
    if w.strip() and not w.startswith("#")
])


class ModerationError(ValueError):
    """Raised with a user-facing message when content is rejected.

    `kind` is "swear" or "link" when the rejection should count as a strike against the author.
    """

    def __init__(self, message, kind=None):
        super().__init__(message)
        self.kind = kind


LINK_RE = re.compile(r"(https?://|www\.|\b[a-z0-9-]+\.(com|net|org|io|bg|ru|info|biz|xyz|shop|link)\b)", re.I)


def contains_link(text):
    return bool(LINK_RE.search(text or ""))


def check_text(text, *, min_len=10, max_len=4000):
    text = (text or "").strip()
    if len(text) < min_len:
        raise ModerationError(f"Review is too short (minimum {min_len} characters).")
    if len(text) > max_len:
        raise ModerationError(f"Review is too long (maximum {max_len} characters).")
    if contains_link(text):
        raise ModerationError("Links are not allowed in reviews.", kind="link")
    if profanity.contains_profanity(text):
        raise ModerationError("Please remove offensive language.", kind="swear")
    return text


class AllowAllChecker:
    """Used in tests / when explicitly configured."""

    def is_safe(self, image):
        return True


class UnavailableChecker:
    """Fail closed: when no NSFW model is installed, uploads are refused instead of waved through."""

    def is_safe(self, image):
        raise ModerationError("Image checking is unavailable right now, so images can't be uploaded.")


def check_image(data, checker):
    """Validate bytes, run the safety checker, return a clean re-encoded copy (EXIF/metadata stripped)."""
    if len(data) > MAX_IMAGE_BYTES:
        raise ModerationError("Each image must be 2 MB or smaller.")
    try:
        img = Image.open(io.BytesIO(data))
        fmt = img.format
        if fmt not in ALLOWED_FORMATS:
            raise ModerationError("Only JPEG, PNG and WEBP images are allowed.")
        if img.width * img.height > MAX_PIXELS:
            raise ModerationError("Image dimensions are too large.")
        img.load()
    except (UnidentifiedImageError, OSError):
        raise ModerationError("That file is not a valid image.")
    if not checker.is_safe(img):
        raise ModerationError("This image was rejected by the safety check.")
    clean = Image.new(img.mode if img.mode in ("RGB", "RGBA", "L") else "RGB", img.size)
    clean.paste(img)
    out = io.BytesIO()
    clean.save(out, format=fmt)
    return out.getvalue(), ALLOWED_FORMATS[fmt]


def save_images(files, upload_dir, checker):
    """Check every file first; only if all pass are they written. Returns the stored file names."""
    files = [f for f in files if f and f.filename]
    if len(files) > MAX_IMAGES:
        raise ModerationError(f"You can attach at most {MAX_IMAGES} images.")
    checked = [check_image(f.read(), checker) for f in files]
    os.makedirs(upload_dir, exist_ok=True)
    names = []
    for data, ext in checked:
        name = f"{secrets.token_hex(12)}.{ext}"
        Path(upload_dir, name).write_bytes(data)
        names.append(name)
    return names


def clean_username(name):
    name = (name or "").strip()
    if not re.fullmatch(r"[\w .-]{3,40}", name):
        raise ModerationError("Username must be 3-40 characters (letters, digits, space, . _ -).")
    if profanity.contains_profanity(name):
        raise ModerationError("Please choose a different username.")
    return name
