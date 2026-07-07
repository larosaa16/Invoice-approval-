"""Invoice Approvals — a small self-hosted app for routing invoices to
department heads for approval.

Development:  python app.py            (localhost only)
Real use:     start_app.bat            (waitress, reachable on the network)
"""

import hmac
import os
import secrets
import shutil
import sqlite3
import time
import uuid
from datetime import datetime
from functools import wraps
from pathlib import Path
from urllib.parse import quote

from flask import (Flask, abort, flash, g, redirect, render_template,
                   request, send_from_directory, session, url_for)

import config

# ---------------------------------------------------------------------------
# Paths — always absolute, so the app works no matter where it's started from
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
INSTANCE_DIR = BASE_DIR / "instance"
UPLOADS_DIR = BASE_DIR / "uploads"
DB_PATH = INSTANCE_DIR / "invoices.db"
SECRET_KEY_PATH = INSTANCE_DIR / "secret_key"

INSTANCE_DIR.mkdir(exist_ok=True)
UPLOADS_DIR.mkdir(exist_ok=True)

ALLOWED_EXTENSIONS = {"pdf", "docx", "xlsx", "doc", "xls"}
MAX_UPLOAD_MB = 15
XLSX_MAX_ROWS = 200
XLSX_MAX_COLS = 30

COMPANY_NAME = getattr(config, "COMPANY_NAME", "") or "Our Company"
ADMIN_PASSWORD = getattr(config, "ADMIN_PASSWORD", "") or ""
BASE_URL = (getattr(config, "BASE_URL", "") or "").rstrip("/")
BACKUP_DIR = (getattr(config, "BACKUP_DIR", "") or "").strip()


def _load_secret_key() -> str:
    """Session-signing key, generated once and reused across restarts."""
    if SECRET_KEY_PATH.exists():
        key = SECRET_KEY_PATH.read_text().strip()
        if key:
            return key
    key = secrets.token_hex(32)
    SECRET_KEY_PATH.write_text(key)
    return key


app = Flask(__name__)
app.config.update(
    SECRET_KEY=_load_secret_key(),
    MAX_CONTENT_LENGTH=MAX_UPLOAD_MB * 1024 * 1024,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
)

# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------
SCHEMA = """
CREATE TABLE IF NOT EXISTS approvers (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    name        TEXT NOT NULL,
    email       TEXT NOT NULL,
    department  TEXT NOT NULL,
    is_active   INTEGER NOT NULL DEFAULT 1,
    created_at  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS invoices (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    token               TEXT NOT NULL UNIQUE,
    original_filename   TEXT NOT NULL,
    stored_filename     TEXT NOT NULL,
    file_ext            TEXT NOT NULL,
    title               TEXT NOT NULL,
    vendor              TEXT,
    amount              TEXT,
    notes               TEXT,
    approver_id         INTEGER REFERENCES approvers(id),
    approver_name       TEXT NOT NULL,
    approver_email      TEXT NOT NULL,
    approver_department TEXT NOT NULL,
    status              TEXT NOT NULL DEFAULT 'pending',
    decision_reason     TEXT,
    created_at          TEXT NOT NULL,
    decided_at          TEXT
);

CREATE INDEX IF NOT EXISTS idx_invoices_token ON invoices(token);
"""

with sqlite3.connect(DB_PATH) as _db:
    _db.executescript(SCHEMA)


def get_db() -> sqlite3.Connection:
    if "db" not in g:
        g.db = sqlite3.connect(DB_PATH, timeout=10)
        g.db.row_factory = sqlite3.Row
    return g.db


@app.teardown_appcontext
def close_db(_exc):
    db = g.pop("db", None)
    if db is not None:
        db.close()


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def backup_data():
    """Mirror the database and invoice files into BACKUP_DIR (e.g. a OneDrive
    folder). Called after every data change. Never deletes from the backup,
    and never lets a backup failure break the app itself."""
    if not BACKUP_DIR:
        return
    try:
        dest = Path(BACKUP_DIR)
        dest.mkdir(parents=True, exist_ok=True)

        # Snapshot the database with SQLite's backup API — safe while the
        # app is running, unlike copying the live file.
        src_conn = sqlite3.connect(DB_PATH, timeout=10)
        try:
            dst_conn = sqlite3.connect(dest / "invoices.db")
            try:
                with dst_conn:
                    src_conn.backup(dst_conn)
            finally:
                dst_conn.close()
        finally:
            src_conn.close()

        uploads_dest = dest / "uploads"
        uploads_dest.mkdir(exist_ok=True)
        for f in UPLOADS_DIR.iterdir():
            if f.name == ".gitkeep" or not f.is_file():
                continue
            target = uploads_dest / f.name
            if not target.exists() or target.stat().st_mtime < f.stat().st_mtime:
                shutil.copy2(f, target)
    except Exception:
        app.logger.exception("Automatic backup to %r failed", BACKUP_DIR)


# ---------------------------------------------------------------------------
# Template helpers
# ---------------------------------------------------------------------------
@app.template_filter("friendly_dt")
def friendly_dt(value):
    """'2026-07-07T14:05:00' -> 'Jul 7, 2026 at 2:05 PM' (works on Windows)."""
    if not value:
        return ""
    try:
        dt = datetime.fromisoformat(value)
    except (TypeError, ValueError):
        return value
    hour = dt.hour % 12 or 12
    ampm = "AM" if dt.hour < 12 else "PM"
    return f"{dt.strftime('%b')} {dt.day}, {dt.year} at {hour}:{dt.minute:02d} {ampm}"


@app.context_processor
def inject_globals():
    if session.get("admin") and "csrf" not in session:
        session["csrf"] = secrets.token_hex(16)
    return {
        "company_name": COMPANY_NAME,
        "csrf_token": session.get("csrf", ""),
    }


# ---------------------------------------------------------------------------
# Auth (Anthony's side only — approvers never log in)
# ---------------------------------------------------------------------------
def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not session.get("admin"):
            return redirect(url_for("login"))
        return view(*args, **kwargs)
    return wrapped


def check_csrf():
    """Validate the hidden token on admin form posts (session-cookie forms)."""
    token = session.get("csrf", "")
    supplied = request.form.get("csrf_token", "")
    if not token or not hmac.compare_digest(token, supplied):
        abort(400)


@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("admin"):
        return redirect(url_for("dashboard"))
    password_not_set = not ADMIN_PASSWORD or ADMIN_PASSWORD == "change-me"
    if request.method == "POST":
        supplied = request.form.get("password", "")
        if password_not_set:
            flash("Set your own password in config.py first, then restart the app.", "error")
        elif hmac.compare_digest(ADMIN_PASSWORD, supplied):
            session.clear()
            session["admin"] = True
            session["csrf"] = secrets.token_hex(16)
            return redirect(url_for("dashboard"))
        else:
            time.sleep(0.5)  # slow down password guessing
            flash("That password isn't right. Try again.", "error")
    return render_template("login.html", password_not_set=password_not_set)


@app.route("/logout")
def logout():
    session.clear()
    flash("You're logged out.", "success")
    return redirect(url_for("login"))


# ---------------------------------------------------------------------------
# Approval links + email drafts
# ---------------------------------------------------------------------------
def approval_link(inv) -> str:
    root = BASE_URL or request.url_root.rstrip("/")
    return root + url_for("approve", token=inv["token"])


def build_email(inv):
    """Returns (mailto_href, subject, body) for the pre-filled Outlook draft."""
    link = approval_link(inv)
    first_name = (inv["approver_name"].split() or ["there"])[0]
    subject = f"Invoice approval needed: {inv['title']}"
    body = (
        f"Hi {first_name},\r\n\r\n"
        "Please review this invoice and approve or deny it using the link below "
        "(no login needed, takes about a minute):\r\n\r\n"
        f"{link}\r\n\r\n"
        "Thank you!"
    )
    mailto = "mailto:{}?subject={}&body={}".format(
        quote(inv["approver_email"], safe="@"), quote(subject), quote(body)
    )
    return mailto, subject, body


# ---------------------------------------------------------------------------
# Invoice file previews
# ---------------------------------------------------------------------------
def build_preview(inv, file_url):
    """Decide how to show the invoice: inline PDF, converted HTML, or download."""
    ext = inv["file_ext"]
    path = UPLOADS_DIR / inv["stored_filename"]
    if ext == "pdf":
        return {"kind": "pdf", "file_url": file_url}
    if ext == "docx":
        try:
            import mammoth
            with open(path, "rb") as f:
                html = mammoth.convert_to_html(f).value
            if html.strip():
                return {"kind": "html", "html": html, "file_url": file_url}
        except Exception:
            pass
        return {"kind": "download", "file_url": file_url}
    if ext == "xlsx":
        try:
            rows, truncated = _xlsx_rows(path)
            if rows:
                return {"kind": "table", "rows": rows, "truncated": truncated,
                        "file_url": file_url}
        except Exception:
            pass
        return {"kind": "download", "file_url": file_url}
    return {"kind": "download", "file_url": file_url}


def _xlsx_rows(path):
    from openpyxl import load_workbook
    wb = load_workbook(path, read_only=True, data_only=True)
    try:
        ws = wb.active
        rows, truncated = [], False
        for i, row in enumerate(ws.iter_rows(values_only=True)):
            if i >= XLSX_MAX_ROWS:
                truncated = True
                break
            if len(row) > XLSX_MAX_COLS:
                truncated = True
            rows.append(["" if v is None else str(v) for v in row[:XLSX_MAX_COLS]])
        return rows, truncated
    finally:
        wb.close()


def send_invoice_file(inv):
    # PDFs open in the browser; Word/Excel download with their original name.
    return send_from_directory(
        UPLOADS_DIR,
        inv["stored_filename"],
        as_attachment=(inv["file_ext"] != "pdf"),
        download_name=inv["original_filename"],
    )


# ---------------------------------------------------------------------------
# Admin: dashboard + invoices
# ---------------------------------------------------------------------------
@app.route("/")
def index():
    if session.get("admin"):
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard():
    db = get_db()
    status = request.args.get("status", "all")
    counts = {"all": 0}
    for row in db.execute("SELECT status, COUNT(*) AS c FROM invoices GROUP BY status"):
        counts[row["status"]] = row["c"]
        counts["all"] += row["c"]
    if status in ("pending", "approved", "denied"):
        invoices = db.execute(
            "SELECT * FROM invoices WHERE status = ? ORDER BY created_at DESC, id DESC",
            (status,),
        ).fetchall()
    else:
        status = "all"
        invoices = db.execute(
            "SELECT * FROM invoices ORDER BY created_at DESC, id DESC"
        ).fetchall()
    return render_template("dashboard.html", invoices=invoices,
                           counts=counts, status=status)


@app.route("/invoices/new", methods=["GET", "POST"])
@login_required
def invoice_new():
    db = get_db()
    approvers = db.execute(
        "SELECT * FROM approvers WHERE is_active = 1 ORDER BY department, name"
    ).fetchall()
    form = {}
    if request.method == "POST":
        check_csrf()
        form = {k: (request.form.get(k) or "").strip()
                for k in ("title", "vendor", "amount", "notes", "approver_id")}
        upload = request.files.get("invoice_file")
        errors = []

        ext = ""
        if upload is None or not upload.filename:
            errors.append("Please choose an invoice file.")
        else:
            ext = upload.filename.rsplit(".", 1)[-1].lower() if "." in upload.filename else ""
            if ext not in ALLOWED_EXTENSIONS:
                errors.append("That file type isn't supported. Please use PDF, Word, or Excel.")

        if not form["title"]:
            errors.append("Please give the invoice a short title (e.g. \"Acme Steel – Inv #4471\").")

        approver = None
        if form["approver_id"]:
            approver = db.execute(
                "SELECT * FROM approvers WHERE id = ? AND is_active = 1",
                (form["approver_id"],),
            ).fetchone()
        if approver is None:
            errors.append("Please choose who should approve this invoice.")

        if errors:
            for e in errors:
                flash(e, "error")
            return render_template("invoice_new.html", approvers=approvers, form=form)

        stored_filename = f"{uuid.uuid4().hex}.{ext}"
        upload.save(UPLOADS_DIR / stored_filename)
        token = secrets.token_urlsafe(32)
        cur = db.execute(
            """INSERT INTO invoices
               (token, original_filename, stored_filename, file_ext,
                title, vendor, amount, notes,
                approver_id, approver_name, approver_email, approver_department,
                status, created_at)
               VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'pending', ?)""",
            (token, upload.filename, stored_filename, ext,
             form["title"], form["vendor"], form["amount"], form["notes"],
             approver["id"], approver["name"], approver["email"], approver["department"],
             now_iso()),
        )
        db.commit()
        backup_data()
        return redirect(url_for("invoice_sent", invoice_id=cur.lastrowid))
    return render_template("invoice_new.html", approvers=approvers, form=form)


def get_invoice_or_404(invoice_id):
    inv = get_db().execute(
        "SELECT * FROM invoices WHERE id = ?", (invoice_id,)
    ).fetchone()
    if inv is None:
        abort(404)
    return inv


@app.route("/invoices/<int:invoice_id>/sent")
@login_required
def invoice_sent(invoice_id):
    inv = get_invoice_or_404(invoice_id)
    mailto, subject, body = build_email(inv)
    return render_template("invoice_sent.html", inv=inv, mailto=mailto,
                           subject=subject, body=body, link=approval_link(inv))


@app.route("/invoices/<int:invoice_id>")
@login_required
def invoice_detail(invoice_id):
    inv = get_invoice_or_404(invoice_id)
    mailto, subject, body = build_email(inv)
    preview = build_preview(inv, url_for("admin_file", invoice_id=inv["id"]))
    return render_template("invoice_detail.html", inv=inv, mailto=mailto,
                           link=approval_link(inv), preview=preview)


@app.route("/invoices/<int:invoice_id>/delete", methods=["POST"])
@login_required
def invoice_delete(invoice_id):
    check_csrf()
    inv = get_invoice_or_404(invoice_id)
    db = get_db()
    db.execute("DELETE FROM invoices WHERE id = ?", (invoice_id,))
    db.commit()
    backup_data()
    try:
        (UPLOADS_DIR / inv["stored_filename"]).unlink(missing_ok=True)
    except OSError:
        pass
    flash(f"Deleted “{inv['title']}”.", "success")
    return redirect(url_for("dashboard"))


@app.route("/files/<int:invoice_id>")
@login_required
def admin_file(invoice_id):
    return send_invoice_file(get_invoice_or_404(invoice_id))


# ---------------------------------------------------------------------------
# Admin: approvers
# ---------------------------------------------------------------------------
def _approver_form_errors(name, email, department):
    errors = []
    if not name:
        errors.append("Please enter the person's name.")
    if not email or "@" not in email:
        errors.append("Please enter a valid email address.")
    if not department:
        errors.append("Please enter their department.")
    return errors


@app.route("/approvers", methods=["GET", "POST"])
@login_required
def approvers():
    db = get_db()
    if request.method == "POST":
        check_csrf()
        name = (request.form.get("name") or "").strip()
        email = (request.form.get("email") or "").strip()
        department = (request.form.get("department") or "").strip()
        errors = _approver_form_errors(name, email, department)
        if errors:
            for e in errors:
                flash(e, "error")
        else:
            db.execute(
                "INSERT INTO approvers (name, email, department, is_active, created_at)"
                " VALUES (?, ?, ?, 1, ?)",
                (name, email, department, now_iso()),
            )
            db.commit()
            backup_data()
            flash(f"Added {name}.", "success")
            return redirect(url_for("approvers"))
    active = db.execute(
        "SELECT * FROM approvers WHERE is_active = 1 ORDER BY department, name"
    ).fetchall()
    inactive = db.execute(
        "SELECT * FROM approvers WHERE is_active = 0 ORDER BY department, name"
    ).fetchall()
    return render_template("approvers.html", active=active, inactive=inactive)


def get_approver_or_404(approver_id):
    row = get_db().execute(
        "SELECT * FROM approvers WHERE id = ?", (approver_id,)
    ).fetchone()
    if row is None:
        abort(404)
    return row


@app.route("/approvers/<int:approver_id>/edit", methods=["GET", "POST"])
@login_required
def approver_edit(approver_id):
    approver = get_approver_or_404(approver_id)
    if request.method == "POST":
        check_csrf()
        name = (request.form.get("name") or "").strip()
        email = (request.form.get("email") or "").strip()
        department = (request.form.get("department") or "").strip()
        errors = _approver_form_errors(name, email, department)
        if errors:
            for e in errors:
                flash(e, "error")
        else:
            db = get_db()
            db.execute(
                "UPDATE approvers SET name = ?, email = ?, department = ? WHERE id = ?",
                (name, email, department, approver_id),
            )
            db.commit()
            backup_data()
            flash("Saved.", "success")
            return redirect(url_for("approvers"))
    return render_template("approver_edit.html", approver=approver)


@app.route("/approvers/<int:approver_id>/deactivate", methods=["POST"])
@login_required
def approver_deactivate(approver_id):
    check_csrf()
    approver = get_approver_or_404(approver_id)
    db = get_db()
    db.execute("UPDATE approvers SET is_active = 0 WHERE id = ?", (approver_id,))
    db.commit()
    backup_data()
    flash(f"Removed {approver['name']} from the list. Past invoices are unaffected.", "success")
    return redirect(url_for("approvers"))


@app.route("/approvers/<int:approver_id>/reactivate", methods=["POST"])
@login_required
def approver_reactivate(approver_id):
    check_csrf()
    approver = get_approver_or_404(approver_id)
    db = get_db()
    db.execute("UPDATE approvers SET is_active = 1 WHERE id = ?", (approver_id,))
    db.commit()
    backup_data()
    flash(f"{approver['name']} is back on the list.", "success")
    return redirect(url_for("approvers"))


# ---------------------------------------------------------------------------
# Approver side (no login — the secret link is the credential)
# ---------------------------------------------------------------------------
def get_invoice_by_token_or_404(token):
    inv = get_db().execute(
        "SELECT * FROM invoices WHERE token = ?", (token,)
    ).fetchone()
    if inv is None:
        abort(404)
    return inv


@app.route("/approve/<token>", methods=["GET", "POST"])
def approve(token):
    inv = get_invoice_by_token_or_404(token)
    db = get_db()
    entered_reason = ""

    if request.method == "POST" and inv["status"] == "pending":
        action = request.form.get("action", "")
        entered_reason = (request.form.get("reason") or "").strip()
        if action not in ("approve", "deny"):
            abort(400)
        if action == "deny" and not entered_reason:
            flash("Please explain briefly why you're denying it, so accounts payable knows what to do next.", "error")
        else:
            new_status = "approved" if action == "approve" else "denied"
            # Single-use, race-safe: only flips if still pending.
            cur = db.execute(
                "UPDATE invoices SET status = ?, decision_reason = ?, decided_at = ?"
                " WHERE token = ? AND status = 'pending'",
                (new_status, entered_reason, now_iso(), token),
            )
            db.commit()
            if cur.rowcount:
                backup_data()
            if cur.rowcount == 0:
                flash("A decision was already recorded for this invoice.", "error")
            return redirect(url_for("approve", token=token))

    inv = get_invoice_by_token_or_404(token)  # re-read in case status changed
    preview = build_preview(inv, url_for("approve_file", token=token))
    return render_template("approve.html", inv=inv, preview=preview,
                           entered_reason=entered_reason)


@app.route("/approve/<token>/file")
def approve_file(token):
    return send_invoice_file(get_invoice_by_token_or_404(token))


# ---------------------------------------------------------------------------
# Friendly error pages
# ---------------------------------------------------------------------------
@app.errorhandler(404)
def err_404(_e):
    return render_template(
        "error.html", title="Page not found",
        message="This link doesn't match anything. If someone sent it to you, "
                "double-check that the whole link was copied, or ask them to resend it.",
    ), 404


@app.errorhandler(400)
def err_400(_e):
    return render_template(
        "error.html", title="Something didn't go through",
        message="The form couldn't be submitted. Please go back and try again.",
    ), 400


@app.errorhandler(413)
def err_413(_e):
    return render_template(
        "error.html", title="File too large",
        message=f"That file is bigger than {MAX_UPLOAD_MB} MB. "
                "Try compressing it or splitting it up.",
    ), 413


@app.errorhandler(500)
def err_500(_e):
    return render_template(
        "error.html", title="Something went wrong",
        message="Sorry — the app hit an unexpected problem. Please try again.",
    ), 500


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=8000,
            debug=os.environ.get("FLASK_DEBUG") == "1")
