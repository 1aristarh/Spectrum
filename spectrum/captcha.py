"""Cloudflare Turnstile (free CAPTCHA). Off when no keys are set, so local development needs nothing."""
import requests
from flask import current_app, request

VERIFY_URL = "https://challenges.cloudflare.com/turnstile/v0/siteverify"


def enabled():
    return bool(current_app.config.get("TURNSTILE_SECRET"))


def verify():
    if not enabled():
        return True
    token = request.form.get("cf-turnstile-response", "")
    if not token:
        return False
    try:
        r = requests.post(VERIFY_URL, data={"secret": current_app.config["TURNSTILE_SECRET"], "response": token,
                                            "remoteip": request.remote_addr}, timeout=8)
        return bool(r.json().get("success"))
    except (requests.RequestException, ValueError):
        return False  # if we cannot confirm a human, we do not let the request through
