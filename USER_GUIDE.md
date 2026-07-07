# User Guide — Invoice Approvals

How to use the app day to day. (For installing it, see `SETUP_GUIDE.md`.)

## One-time: add your department heads

1. Log in and click **Approvers** in the top menu.
2. For each department head, enter their **name**, **email**, and **department**,
   and click **Add**.

You only do this once — after that they're in the dropdown every time.
If someone leaves or changes roles, use **Edit** or **Remove** on the same page
(past invoices keep their history either way).

## Sending an invoice for approval (the daily routine)

1. Save the invoice from your email to your computer (PDF, Word, or Excel).
2. In the app, click **New Invoice**.
3. Choose the file, type a short **title** (e.g. "Acme Steel – Inv #4471"),
   optionally add the vendor, amount, and a note, and pick the **approver**
   from the dropdown. Click **Save & prepare the email**.
4. On the next page, click **✉️ Open email draft**. A ready-made email opens
   in Outlook — recipient, subject, and approval link already filled in.
   **Just press Send.** (You can add a personal note first if you like.)
5. Done. Go back to the dashboard — the invoice shows as **Waiting**.

> **Prefer Teams?** The same page has the approval link with a **Copy** button —
> paste it into a chat instead of sending the email.

## What the department head sees

They click the link in the email (no login, no app to install) and get a page
with the invoice details, a preview of the file, and two big buttons:

- **✓ Approve** — a comment is optional
- **✗ Deny** — a comment is required, so you always know *why*

Once they decide, the page locks: opening the link again just shows the
decision that was recorded. They can't change it and neither can anyone else
who gets the link afterward.

## Checking on things

The **Dashboard** shows every invoice, newest first. Use the filter chips
(**Waiting / Approved / Denied**) to see what's outstanding. Click any invoice
to see the full details, the approver's comment, and the file.

- **Someone lost the email?** Open the invoice on the dashboard and click
  **Open email draft** again, or copy the link — same link, still works.
- **Wrong file or wrong person?** Open the invoice, delete it, and send a new
  one. (Deleting removes the file and its link permanently.)
- **Someone denied it?** Their reason is right on the dashboard. Fix the issue
  with the vendor and send the corrected invoice as a new request.

## Frequently asked questions

**A department head says the link won't open.**
The app computer is probably asleep or off, or they're not on the office
network. See the troubleshooting table at the end of `SETUP_GUIDE.md`.

**Can two people approve the same invoice?**
Each invoice goes to exactly one person. If two departments share a cost,
upload the invoice twice — once per approver.

**Is this secure?**
Each approval link contains a long random code that can't be guessed, links
lock after one decision, your dashboard is password-protected, and all files
stay on your company's own computer — nothing is stored on the internet.

**What should I back up?**
Nothing, once automatic backup is set up (Step 7 of `SETUP_GUIDE.md`): the app
copies every invoice and all approval records into your OneDrive folder each
time anything changes. Note that deleting an invoice in the app leaves its
copy in the backup folder — tidy that folder by hand if you want it gone.
If the app computer ever dies, the SETUP_GUIDE explains how to restore from
the backup.
