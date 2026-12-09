"""Tell the shop dashboard about a new lead so it blinks orange on the shop TV.

Needs these environment variables on Render (nothing is sent without them):
  DASHBOARD_URL  e.g. https://shop-dashboard-gnjl.onrender.com
  LEAD_TOKEN     same value as LEAD_TOKEN on the dashboard service
"""
import json
import os
import threading
import urllib.request


def _post(source, name, detail):
    url = os.environ.get("DASHBOARD_URL", "").strip().rstrip("/")
    token = os.environ.get("LEAD_TOKEN", "").strip()
    if not (url and token):
        return
    try:
        req = urllib.request.Request(
            url + "/api/lead",
            data=json.dumps({"source": source, "name": name, "detail": detail}).encode(),
            headers={"Content-Type": "application/json", "X-Lead-Token": token})
        urllib.request.urlopen(req, timeout=8).read()
    except Exception:
        pass  # never block or break the customer's request


def new_lead(source, name="", detail=""):
    """Fire and forget, in the background."""
    threading.Thread(target=_post, args=(source, name, detail), daemon=True).start()
