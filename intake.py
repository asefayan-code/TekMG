"""Staff intake station (/tek-intek) and the customer photo/video upload page (/upload).

The intake station used to be its own Node app (Tek-Intek); this is the same API in Flask so it
runs as part of the website. Needs INTAKE_PIN in the environment (the RepairShopr key is the
one the site already uses).
"""
import datetime
import hmac
import json
import os
import re
import secrets
import tempfile
import time
import urllib.parse
import urllib.request

from flask import Blueprint, jsonify, make_response, render_template, request, send_from_directory

from ticketlookup import _call, api_key

bp = Blueprint("intake", __name__)
BASE = os.path.dirname(os.path.abspath(__file__))
UPLOAD_DIR = os.path.join(tempfile.gettempdir(), "tekmg-uploads")
MAX_FILE = 60 * 1024 * 1024
KEEP_SECONDS = 15 * 60  # long enough for RepairShopr to download the file

SUBJ_SCHEDULE = "Pickup / Delivery"
SUBJ_SCHEDULE_DONE = "Pickup / Delivery done"
SUBJ_ITEMS = "Came in with unit"
SUBJ_RETURNED = "Returned to customer"
SERVICE_TYPES = ["Pickup", "Delivery", "Delivery and setup"]
REFERRALS = "Google,ChatGPT,Claude,Yelp,Facebook,eBay,Manufacturer,Friend,Repeat Customer,Other"
LINKS = [
    ("RepairShopr", "https://techmediagroup.repairshopr.com"),
    ("Shop dashboard", "https://shop-dashboard-gnjl.onrender.com"),
    ("Customer start ticket", "https://tekmediagroup.com/start-ticket"),
    ("Customer ticket status", "https://tekmediagroup.com/ticket-status"),
    ("TekMG website", "https://tekmg.com"),
    ("Tek Media Group website", "https://tekmediagroup.com"),
    ("Fujinon lens repair site", "https://fujinonlensrepair.com"),
    ("Canon lens repair site", "https://canonlensrepair.com"),
    ("RingCentral", "https://app.ringcentral.com"),
    ("Gmail", "https://mail.google.com"),
    ("Google Drive", "https://drive.google.com"),
    ("eBay", "https://www.ebay.com/sh/ovw"),
    ("Amazon", "https://www.amazon.com"),
]


class Problem(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


@bp.errorhandler(Problem)
def _problem(e):
    return jsonify(error=str(e)), e.status


@bp.errorhandler(RuntimeError)
@bp.errorhandler(OSError)
def _upstream(e):
    print("intake error: %s" % e)
    return jsonify(error="RepairShopr did not answer. Try again."), 502


# ---------- wrong-guess limit (PIN and work order / name) ----------
_fails = {}


def _ip():
    return (request.headers.get("X-Forwarded-For") or request.remote_addr or "").split(",")[0].strip()


def _recent(key):
    now = time.time()
    _fails[key] = [t for t in _fails.get(key, []) if now - t < 600]
    return _fails[key]


def _locked(kind):
    return len(_recent((kind, _ip()))) >= 8 or len(_recent((kind, "*"))) >= 60


def _fail(kind):
    for who in (_ip(), "*"):
        _recent((kind, who)).append(time.time())


# ---------- files RepairShopr downloads from us ----------
def _sweep():
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    for name in os.listdir(UPLOAD_DIR):
        path = os.path.join(UPLOAD_DIR, name)
        try:
            if time.time() - os.path.getmtime(path) > KEEP_SECONDS:
                os.remove(path)
        except OSError:
            pass


def _kind(head):
    """File extension from the file's first bytes; None when it is not a picture, film or recording."""
    if head[:3] == b"\xff\xd8\xff":
        return ".jpg"
    if head[4:8] == b"ftyp":
        return ".mp4"
    if head[:4] == b"\x1a\x45\xdf\xa3":
        return ".webm"
    if head[:4] == b"OggS":
        return ".ogg"
    return None


def _save(f):
    head = f.stream.read(12)
    f.stream.seek(0)
    ext = _kind(head)
    if not ext:
        raise Problem("That file is not a picture or video we can take.")
    _sweep()
    name = secrets.token_hex(16) + ext
    path = os.path.join(UPLOAD_DIR, name)
    f.save(path)
    if os.path.getsize(path) > MAX_FILE:
        os.remove(path)
        raise Problem("That file is too large (60 MB max).", 413)
    return name


def _attach(ticket_id, files):
    """files: list of (saved name, name to show on the ticket)."""
    root = "https://" + request.host
    _call("POST", "tickets/%s/attach_file_url" % ticket_id,
          body={"files": [{"url": "%s/tek-intek/files/%s" % (root, saved), "filename": shown}
                          for saved, shown in files]})


@bp.route("/tek-intek/files/<name>")
def files(name):
    return send_from_directory(UPLOAD_DIR, name, max_age=0)


# ---------- RepairShopr helpers ----------
def _ticket_by_number(number):
    n = re.sub(r"\D", "", str(number or ""))[:12]
    if not n:
        return None
    data = _call("GET", "tickets", params={"number": n})
    t = next((x for x in data.get("tickets") or [] if str(x.get("number")) == n), None)
    return _with_comments(t) if t else None


def _with_comments(t):
    if isinstance(t.get("comments"), list):
        return t
    data = _call("GET", "tickets/%s" % t["id"])
    return data.get("ticket") or data


def _note(ticket_id, subject, body, hidden=True):
    _call("POST", "tickets/%s/comment" % ticket_id,
          body={"subject": subject, "body": body, "hidden": hidden, "do_not_email": True})


def _customer_name(t):
    c = t.get("customer") or {}
    return t.get("customer_business_then_name") or c.get("business_then_name") or c.get("fullname") or ""


def _last_comment(t, subjects):
    rows = sorted(t.get("comments") or [], key=lambda c: (str(c.get("created_at") or ""), c.get("id") or 0))
    rows = [c for c in rows if c.get("subject") in subjects]
    return rows[-1] if rows else None


def _items(values):
    return [line.strip() for v in values or [] for line in str(v).split("\n") if line.strip()]


def _schedule_body(f):
    return "\n".join([
        "Type: %s" % f.get("service_type", ""),
        "Date: %s" % f.get("service_date", ""),
        "City: %s" % f.get("service_city", ""),
        "Special instructions: %s" % re.sub(r"\s*\n\s*", " / ", f.get("service_instructions", "")),
    ])


def _parse_schedule(body):
    def get(k):
        m = re.search(r"^%s:[ \t]*(.*)$" % k, body or "", re.M | re.I)
        return m.group(1).strip() if m else ""
    return {"type": get("Type"), "date": get("Date"), "city": get("City"), "instructions": get("Special instructions")}


def _pages(params, max_pages):
    out = []
    for page in range(1, max_pages + 1):
        data = _call("GET", "tickets", params=dict(params, page=page))
        out += data.get("tickets") or []
        if page >= int((data.get("meta") or {}).get("total_pages") or 1):
            break
    return out


# ---------- the station ----------
@bp.route("/tek-intek")
@bp.route("/tek-intek/")
def station():
    resp = send_from_directory(os.path.join(BASE, "intake"), "index.html", max_age=0)
    resp.headers["X-Robots-Tag"] = "noindex"
    return resp


@bp.before_request
def _need_pin():
    if not request.path.startswith("/tek-intek/api/"):
        return None
    pin = os.environ.get("INTAKE_PIN", "").strip()
    if not pin or not api_key():
        return jsonify(error="Intake is not set up yet (INTAKE_PIN is missing)."), 503
    if _locked("pin"):
        return jsonify(error="Too many wrong PINs. Wait 10 minutes."), 429
    if not hmac.compare_digest(request.headers.get("x-intake-pin", "").encode(), pin.encode()):
        _fail("pin")
        return jsonify(error="Wrong PIN"), 401
    return None


@bp.route("/tek-intek/api/ping")
def ping():
    return jsonify(ok=True)


@bp.route("/tek-intek/api/config")
def config():
    problem_types = ["Repair"]
    technicians = []
    try:
        s = _call("GET", "tickets/settings")
        problem_types = s.get("problem_types") or problem_types
    except Exception as e:
        print("problem types not loaded: %s" % e)
    try:
        for x in _call("GET", "users").get("users") or []:
            if isinstance(x, list):
                uid, name = x[0], x[1]
            else:
                uid, name = x.get("id"), x.get("full_name") or x.get("name") or x.get("email")
            if uid and name:
                technicians.append({"id": uid, "name": name})
    except Exception as e:
        print("technicians not loaded: %s" % e)
    return jsonify(referralSources=REFERRALS.split(","), problemTypes=problem_types, technicians=technicians,
                   serviceTypes=SERVICE_TYPES, links=[{"label": a, "url": b} for a, b in LINKS],
                   hubUrl=os.environ.get("HUB_URL", ""))


@bp.route("/tek-intek/api/inventory")
def inventory():
    q = request.args.get("q", "").strip()
    if len(q) < 2:
        return jsonify(products=[])
    rows = (_call("GET", "products", params={"query": q}).get("products") or [])[:50]
    return jsonify(products=[{
        "id": p.get("id"), "name": p.get("name") or "", "description": p.get("description") or "",
        "quantity": None if p.get("maintain_stock") is False else p.get("quantity"),
        "price": p.get("price_retail"), "upc": p.get("upc_code") or ""} for p in rows])


@bp.route("/tek-intek/api/technicians/<int:uid>")
def technician(uid):
    now = datetime.datetime.now(datetime.timezone.utc)
    this_month = now.strftime("%Y-%m-01")
    last_month = (now.replace(day=1) - datetime.timedelta(days=1)).strftime("%Y-%m-01")
    mine = lambda t: not t.get("user_id") or int(t["user_id"]) == uid

    def row(t):
        days = None
        if t.get("created_at"):
            try:
                made = datetime.datetime.fromisoformat(t["created_at"].replace("Z", "+00:00"))
                days = max(0, (now - made).days)
            except (ValueError, TypeError):
                pass
        return {"number": t.get("number"), "customer": _customer_name(t), "subject": t.get("subject") or "",
                "status": t.get("status") or "", "days": days}

    opened = [row(t) for t in _pages({"user_id": uid, "status": "Not Closed"}, 5)
              if mine(t) and t.get("status") != "Resolved"]
    opened.sort(key=lambda r: -(r["days"] or 0))
    done = [t for t in _pages({"user_id": uid, "status": "Resolved", "resolved_after": last_month}, 5)
            if mine(t) and str(t.get("resolved_at") or "") >= last_month]
    done_this = sorted([t for t in done if str(t["resolved_at"]) >= this_month],
                       key=lambda t: str(t["resolved_at"]), reverse=True)
    return jsonify(open=opened, openCount=len(opened), over30=sum((r["days"] or 0) > 30 for r in opened),
                   doneThisMonth=len(done_this), doneLastMonth=len(done) - len(done_this),
                   recentDone=[dict(row(t), resolved=str(t["resolved_at"])[:10]) for t in done_this[:25]])


@bp.route("/tek-intek/api/schedule", methods=["GET", "POST"])
def schedule():
    if request.method == "POST":
        f = request.get_json(silent=True) or {}
        if f.get("service_type") not in SERVICE_TYPES:
            raise Problem("Pick pickup, delivery, or delivery and setup")
        t = _ticket_by_number(f.get("ticket_number"))
        if not t:
            raise Problem("No ticket #%s" % f.get("ticket_number"), 404)
        _note(t["id"], SUBJ_SCHEDULE, _schedule_body(f))
        return jsonify(ok=True, ticketNumber=t.get("number"), customer=_customer_name(t))
    rows = []
    for t in _pages({"status": "Not Closed"}, 10):
        t = _with_comments(t)
        c = _last_comment(t, [SUBJ_SCHEDULE, SUBJ_SCHEDULE_DONE])
        if c and c.get("subject") == SUBJ_SCHEDULE:
            rows.append(dict(_parse_schedule(c.get("body")), ticketId=t["id"], ticketNumber=t.get("number"),
                             customer=_customer_name(t)))
    rows.sort(key=lambda r: (r["date"] or "9999", r["city"]))
    return jsonify(rows=rows)


@bp.route("/tek-intek/api/schedule/<int:ticket_id>/done", methods=["POST"])
def schedule_done(ticket_id):
    _note(ticket_id, SUBJ_SCHEDULE_DONE, "Marked done %s" % datetime.date.today().isoformat())
    return jsonify(ok=True)


@bp.route("/tek-intek/api/tickets/<number>/items")
def ticket_items(number):
    t = _ticket_by_number(number)
    if not t:
        raise Problem("No ticket #%s" % number, 404)
    c = _last_comment(t, [SUBJ_ITEMS])
    r = _last_comment(t, [SUBJ_RETURNED])
    return jsonify(ticketId=t["id"], ticketNumber=t.get("number"), customer=_customer_name(t),
                   subject=t.get("subject") or "", items=_items([c.get("body")]) if c else [],
                   lastCheck=r.get("body") if r else "")


@bp.route("/tek-intek/api/tickets/<int:ticket_id>/returned", methods=["POST"])
def returned(ticket_id):
    f = request.get_json(silent=True) or {}
    _note(ticket_id, SUBJ_RETURNED, "Returned: %s\nNOT returned: %s" % (
        ", ".join(_items(f.get("returned"))) or "nothing", ", ".join(_items(f.get("missing"))) or "nothing"))
    return jsonify(ok=True)


@bp.route("/tek-intek/api/customers/search")
def customers():
    q = request.args.get("q", "").strip()
    if len(q) < 2:
        return jsonify(customers=[])
    rows = (_call("GET", "customers", params={"query": q}).get("customers") or [])[:15]
    return jsonify(customers=[{
        "id": c.get("id"),
        "name": c.get("fullname") or " ".join(filter(None, [c.get("firstname"), c.get("lastname")])) or c.get("business_name"),
        "business": c.get("business_name") or "",
        "phone": c.get("phone") or c.get("mobile") or "",
        "address": ", ".join(filter(None, [c.get("address"), c.get("city"), c.get("state"), c.get("zip")])),
        "city": c.get("city") or ""} for c in rows])


@bp.route("/tek-intek/api/read-label", methods=["POST"])
def read_label():
    """Uses Claude when ANTHROPIC_API_KEY is set; otherwise 501 and the browser reads the label itself."""
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise Problem("No AI reader set up", 501)
    f = request.files.get("label")
    if not f:
        raise Problem("No picture")
    import base64
    body = {"model": os.environ.get("LABEL_MODEL", "claude-haiku-4-5"), "max_tokens": 200, "messages": [{
        "role": "user", "content": [
            {"type": "image", "source": {"type": "base64", "media_type": "image/jpeg",
                                          "data": base64.b64encode(f.read()).decode()}},
            {"type": "text", "text": 'This is the rating label / serial plate of a piece of electronics. Reply with '
             'JSON only: {"make":"","model":"","serial":""}. make is the brand. Copy model and serial exactly as '
             'printed. Use "" for anything you cannot read with confidence.'}]}]}
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", data=json.dumps(body).encode(),
                                 headers={"content-type": "application/json", "x-api-key": key,
                                          "anthropic-version": "2023-06-01"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    m = re.search(r"\{[\s\S]*\}", (data.get("content") or [{}])[0].get("text", ""))
    try:
        j = json.loads(m.group(0)) if m else {}
    except ValueError:
        j = {}
    return jsonify({k: str(j.get(k) or "").strip()[:60] for k in ("make", "model", "serial")})


@bp.route("/tek-intek/api/intake", methods=["POST"])
def intake():
    f = request.form.to_dict()
    warnings = []
    customer_id = int(f["customer_id"]) if f.get("customer_id", "").isdigit() else None
    if not customer_id:
        missing = [k for k in ("firstname", "lastname", "phone", "address", "city", "state", "zip")
                   if not f.get(k, "").strip()]
        if missing:
            raise Problem("Missing: %s" % ", ".join(missing))

    photos = [(_save(x), x.filename or "") for x in request.files.getlist("photos")[:12]]
    audio = [_save(x) for x in request.files.getlist("audio")[:1]]
    video = [_save(x) for x in request.files.getlist("video")[:1]]

    if not customer_id:
        fields = {k: f[k] for k in ("firstname", "lastname", "business_name", "phone", "email", "address",
                                    "city", "state", "zip", "referred_by") if f.get(k)}
        made = _call("POST", "customers", body=fields)
        customer_id = (made.get("customer") or made).get("id")

    make, model, serial = f.get("make", ""), f.get("model", ""), f.get("serial", "")
    name = " ".join(filter(None, [make, model]))
    asset_id = None
    try:
        asset = {"customer_id": customer_id, "name": name or "Equipment",
                 "asset_type_name": os.environ.get("DEFAULT_ASSET_TYPE", "Equipment")}
        if serial:
            asset["asset_serial"] = serial
        a = _call("POST", "customer_assets", body=asset)
        asset_id = (a.get("asset") or a.get("customer_asset") or a).get("id")
    except Exception as e:
        print("asset create failed: %s" % e)
        warnings.append("Equipment record was not created; make/model/serial are in the ticket notes instead.")

    ticket = {"customer_id": customer_id,
              "subject": ("%s - %s" % (name, f.get("problem", "")[:60])).strip(),
              "status": os.environ.get("DEFAULT_TICKET_STATUS", "New"),
              "comment_subject": "Intake",
              "comment_body": "%s\n\nMake: %s\nModel: %s\nSerial: %s" % (
                  f.get("problem", ""), make or "-", model or "-", serial or "-"),
              "comment_hidden": True, "comment_do_not_email": True}
    if f.get("problem_type"):
        ticket["problem_type"] = f["problem_type"]
    if f.get("user_id", "").isdigit():
        ticket["user_id"] = int(f["user_id"])
    if asset_id:
        ticket["asset_ids"] = [asset_id]
    made = _call("POST", "tickets", body=ticket)
    t = made.get("ticket") or made
    tid, number = t["id"], t.get("number") or t["id"]

    def attempt(warning, fn, *args, **kwargs):
        try:
            fn(*args, **kwargs)
        except Exception as e:
            print("%s %s" % (warning, e))
            warnings.append(warning)

    if f.get("public_notes", "").strip():
        attempt("Public notes failed to save.", _note, tid, "Intake notes", f["public_notes"], hidden=False)
    if f.get("private_notes", "").strip():
        attempt("Private notes failed to save.", _note, tid, "Internal intake notes", f["private_notes"])
    items = _items(request.form.getlist("items"))
    if items:
        attempt("The list of what came in with the unit failed to save.", _note, tid, SUBJ_ITEMS, "\n".join(items))
    if f.get("service_type") in SERVICE_TYPES:
        attempt("Pickup/delivery details failed to save.", _note, tid, SUBJ_SCHEDULE, _schedule_body(f))
    if photos:
        attempt("Photos did not attach.", _attach, tid, [
            (saved, "intake-%s-%s.jpg" % (number, "label" if orig.lower().startswith("label") else i + 1))
            for i, (saved, orig) in enumerate(photos)])
    if audio:
        attempt("The voice recording did not attach. The typed-out words are still on the ticket.", _attach, tid,
                [(audio[0], "intake-%s-customer-recording%s" % (number, os.path.splitext(audio[0])[1]))])
    if video:
        attempt("The video did not attach.", _attach, tid,
                [(video[0], "intake-%s-video%s" % (number, os.path.splitext(video[0])[1]))])
    return jsonify(ok=True, ticketId=tid, ticketNumber=t.get("number"), customerId=customer_id, warnings=warnings)


# ---------- photo / video upload onto an existing work order ----------
def _norm(s):
    return re.sub(r"[^a-z0-9]", "", str(s or "").lower())


def _work_order(number, name):
    """The ticket, only when the last name or business name matches its customer."""
    want = _norm(name)
    if len(want) < 2:
        return None
    t = _ticket_by_number(number)
    if not t or not t.get("customer_id"):
        return None
    data = _call("GET", "customers/%s" % t["customer_id"])
    c = data.get("customer") or data
    names = {_norm(c.get("lastname")), _norm(c.get("business_name"))}
    return t if want in names else None


@bp.route("/upload")
def upload_page():
    resp = make_response(render_template("upload.html"))
    resp.headers["X-Robots-Tag"] = "noindex"
    return resp


@bp.route("/upload/file", methods=["POST"])
def upload_file():
    if not api_key():
        raise Problem("Uploading is not available right now.", 503)
    if _locked("upload"):
        raise Problem("Too many tries. Wait a few minutes and try again.", 429)
    t = _work_order(request.form.get("work_order"), request.form.get("name"))
    if not t:
        _fail("upload")
        raise Problem("No match. Check the work order number and the last name or business name.", 404)
    f = request.files.get("file")
    if not f:
        raise Problem("No file")
    saved = _save(f)
    ext = os.path.splitext(saved)[1]
    if ext == ".ogg":
        raise Problem("Only pictures and video.")
    number = t.get("number") or t["id"]
    _attach(t["id"], [(saved, "upload-%s-%s%s" % (number, saved[:6], ext))])
    return jsonify(ok=True, workOrder=number)
