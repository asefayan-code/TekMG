"""Upload Footage: a customer adds photos/video to their RepairShopr work order.

The customer gives last name + work order number; both must match. RepairShopr
pulls each file from a short-lived private link on this site (attach_file_url).
Files live on disk so every gunicorn worker can serve them.
"""
import os
import re
import secrets
import shutil
import tempfile
import time

import ticketlookup

HOLD = os.path.join(tempfile.gettempdir(), "tek_footage")
TTL = 6 * 3600
MAX_FILE = 150 * 1024 * 1024
MAX_HELD = 600 * 1024 * 1024
TYPES = {".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".png": "image/png", ".heic": "image/heic",
         ".webp": "image/webp", ".gif": "image/gif", ".mp4": "video/mp4", ".mov": "video/quicktime",
         ".webm": "video/webm", ".m4v": "video/mp4"}


def find_ticket(number, last):
    """The ticket with this work order number, only if the customer's last name or business name matches."""
    n = re.sub(r"\D", "", number or "")
    if not n or not ticketlookup._norm(last):
        return None
    rows = ticketlookup._get("tickets", number=n).get("tickets") or []
    t = next((x for x in rows if str(x.get("number")) == n), None)
    if not t:
        return None
    c = ticketlookup._get("customers/%s" % t.get("customer_id"))
    c = c.get("customer") or c
    business = ticketlookup._norm(c.get("business_name"))
    ok = ticketlookup._last_matches(c, last) or ticketlookup._norm(last) == business
    return t if ok else None


def _purge():
    os.makedirs(HOLD, exist_ok=True)
    held = []
    for token in os.listdir(HOLD):
        d = os.path.join(HOLD, token)
        try:
            age = time.time() - os.path.getmtime(d)
            size = sum(os.path.getsize(os.path.join(d, f)) for f in os.listdir(d))
        except OSError:
            continue
        if age > TTL:
            shutil.rmtree(d, ignore_errors=True)
        else:
            held.append((age, size, d))
    total = sum(h[1] for h in held)
    for age, size, d in sorted(held, reverse=True):  # oldest first
        if total <= MAX_HELD:
            break
        shutil.rmtree(d, ignore_errors=True)
        total -= size


def held_path(token, name):
    if not re.fullmatch(r"[A-Za-z0-9_-]{30,60}", token or ""):
        return None
    path = os.path.join(HOLD, token, os.path.basename(name or ""))
    return path if os.path.isfile(path) else None


def mark_picked_up(token):
    try:
        open(os.path.join(HOLD, token, ".picked"), "w").close()
    except OSError:
        pass


def attach(ticket, upload, site_url):
    """Hold one uploaded file and have RepairShopr pull it onto the ticket."""
    stem, ext = os.path.splitext(os.path.basename((upload.filename or "").replace("\\", "/")))
    ext = ext.lower()
    if ext not in TYPES:
        raise ValueError("Only photos and videos can be uploaded.")
    stem = re.sub(r"[^A-Za-z0-9_-]+", "_", stem).strip("_")[:40] or "file"
    name = "%s_customer_%s%s" % (ticket.get("number"), stem, ext)
    _purge()
    token = secrets.token_urlsafe(32)
    folder = os.path.join(HOLD, token)
    os.makedirs(folder)
    try:
        path = os.path.join(folder, name)
        upload.save(path)
        size = os.path.getsize(path)
        if not size:
            raise ValueError("The file came through empty. Try again.")
        if size > MAX_FILE:
            raise ValueError("That file is over 150 MB. Send a shorter clip.")
        url = "%s/footage-file/%s/%s" % (site_url, token, name)
        ticketlookup._call("POST", "tickets/%s/attach_file_url" % ticket["id"],
                           body={"files": [{"url": url, "filename": name}]}, timeout=90)
    except Exception:
        shutil.rmtree(folder, ignore_errors=True)
        raise
    return name
