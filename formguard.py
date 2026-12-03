"""Invisible spam guard for the website forms (no CAPTCHA for customers).

Each form page carries a hidden signed timestamp. A submission is treated as a robot when the
token is missing or tampered with (a script posting straight to the form), or when the form was
submitted less than MIN_SECONDS after the page was served (a script filling it instantly).
Works together with the hidden "website" honeypot field and the per-visitor rate limit.
"""
import hashlib
import hmac
import os
import time

MIN_SECONDS = 4


def _secret():
    s = os.environ.get("FORM_SECRET", "").strip()
    if s:
        return s
    try:
        import ticketlookup
        return ticketlookup.api_key()
    except Exception:
        return ""


def _sig(ts, secret):
    return hmac.new(secret.encode(), str(ts).encode(), hashlib.sha256).hexdigest()[:24]


def token():
    """Value for the hidden "ft" field; empty when no secret is configured (guard off)."""
    secret = _secret()
    if not secret:
        return ""
    ts = int(time.time())
    return f"{ts}.{_sig(ts, secret)}"


def is_bot(form):
    """True when the submitted form looks like it was not filled in by a person."""
    secret = _secret()
    if not secret:
        return False
    raw = (form.get("ft") or "").strip()
    try:
        ts, sig = raw.split(".", 1)
        ts = int(ts)
    except ValueError:
        return True
    if not hmac.compare_digest(sig, _sig(ts, secret)):
        return True
    return (time.time() - ts) < MIN_SECONDS
