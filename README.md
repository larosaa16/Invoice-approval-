# Invoice Approvals

A small self-hosted web app for routing invoices to department heads for
approval. Built for a non-technical accounts-payable coordinator: upload an
invoice, pick the approver, and the app prepares an Outlook email containing a
secure one-time approval link. The approver clicks it (no login), previews the
invoice in the browser, and hits **Approve** or **Deny** with a reason.
A password-protected dashboard tracks every invoice's status.

- **Setting it up on the office PC:** see [`SETUP_GUIDE.md`](SETUP_GUIDE.md)
- **Using it day to day:** see [`USER_GUIDE.md`](USER_GUIDE.md)

## How it works

- **Flask + SQLite**, one process, no ORM, no build tools. The whole app is
  `app.py`; the schema is created automatically on first run.
- **No server-side email.** The app builds a `mailto:` draft (recipient,
  subject, body with the approval link) so sending happens from the user's own
  Outlook — no SMTP credentials, no Graph API, nothing for IT to enable.
- **Approval links are capabilities**: `secrets.token_urlsafe(32)` per invoice.
  Decisions are single-use, enforced race-safely in SQL
  (`UPDATE … WHERE token = ? AND status = 'pending'`). After a decision the
  link shows a read-only record.
- **Approver snapshot**: the approver's name/email/department are copied onto
  the invoice at send time, so editing or removing an approver never rewrites
  history.
- **Previews**: PDFs render in an `<iframe>` (browser-native viewer, with a
  full-screen/download button for phones); `.docx` converts to HTML via
  mammoth; `.xlsx` renders as a capped table via openpyxl; legacy `.doc`/`.xls`
  fall back to a download button.
- **Uploads** are extension-allowlisted (`pdf, docx, xlsx, doc, xls`), capped
  at 15 MB, and stored under generated UUID names (the original filename is
  display-only), served via `send_from_directory`.
- **Automatic backup**: if `BACKUP_DIR` is set in `config.py` (typically a
  OneDrive-synced folder), every data change triggers a mirror of the database
  (via SQLite's online backup API — safe while the app runs, unlike copying
  the live file) and the uploads folder into that directory. Failures are
  logged, never user-facing, and the backup is never pruned — deleted invoices
  remain there by design. The live DB intentionally stays *outside* OneDrive:
  sync engines and open SQLite files don't mix.
- **Admin auth**: single password from `config.py` (constant-time compare),
  session cookie (`HttpOnly`, `SameSite=Lax`), and a per-session CSRF token on
  admin forms. Approver POSTs don't need CSRF tokens — the secret URL is the
  credential and no session rides the request.

## Development

```bash
pip install -r requirements.txt
python scripts/make_sample_pdf.py   # regenerate the test invoice (optional)
python app.py                       # dev server on http://127.0.0.1:8000
```

Set a password in `config.py` before logging in. Runtime data lands in
`instance/` (SQLite DB + session key) and `uploads/` — both gitignored.

Production entry point (what `start_app.bat` runs):

```bash
python -m waitress --listen=0.0.0.0:8000 app:app
```

## Layout

```
app.py              the whole application
config.py           the only file the end user edits (password, company, BASE_URL)
templates/          Jinja templates (base = admin, approve_base = approver-facing)
static/style.css    single stylesheet
start_app.bat       Windows launcher (creates venv, installs deps, runs waitress)
setup_firewall.bat  one-time Windows firewall rule for port 8000
scripts/            sample-PDF generator
samples/            committed sample invoice for testing
```

## Notes / accepted trade-offs

- Served over plain HTTP on the LAN. Intentional: an internal tool behind the
  office network, and a self-signed cert would train non-technical users to
  click through browser warnings. Do not port-forward this to the internet.
- `.docx` preview HTML is inserted unsanitized (`|safe`); the only person who
  can upload files is the authenticated admin, so stored-XSS risk is accepted.
- One approver per invoice by design; shared costs are sent as two invoices.
