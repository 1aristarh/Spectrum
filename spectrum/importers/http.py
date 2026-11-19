"""Polite HTTP: identifying User-Agent, timeouts, retry with growing delays."""
import logging
import time

import requests

log = logging.getLogger(__name__)

UA = "SpectrumBot/0.1 (student project; polite, low-rate)"
BROWSER_UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/124 Safari/537.36"


def get(url, *, params=None, headers=None, tries=3, base_delay=2.0, timeout=60, sleep=time.sleep):
    """GET with up to `tries` attempts; the wait doubles each time (2s, 4s, ...).

    Raises the last error when every attempt fails, so the caller can decide to try again tomorrow.
    """
    h = {"User-Agent": UA, **(headers or {})}
    last = None
    for attempt in range(tries):
        try:
            r = requests.get(url, params=params, headers=h, timeout=timeout)
            if r.status_code == 429 or r.status_code >= 500:
                raise requests.HTTPError(f"{r.status_code} from {url}")
            r.raise_for_status()
            return r
        except requests.RequestException as e:
            last = e
            log.warning("GET %s failed (%s), attempt %d/%d", url, e, attempt + 1, tries)
            if attempt < tries - 1:
                sleep(base_delay * (2 ** attempt))
    raise last
