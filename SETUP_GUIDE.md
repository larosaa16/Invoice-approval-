# Setup Guide — Invoice Approvals

This guide gets the app running on an **office Windows computer that stays on**
(your desktop or a spare PC). No IT knowledge needed — just follow the steps in
order. Total time: about 20 minutes, one time only.

> **Why an office computer?** The invoice files and approval records stay on
> your company's own machine — nothing is stored on the internet. The only
> catch: the computer must be **on and awake** for approval links to work, and
> coworkers must be on the office network (or VPN).

---

## Step 1 — Install Python (one time)

1. On the computer that will run the app, open your web browser and go to
   **python.org/downloads**.
2. Click the big yellow **Download Python** button and open the file it downloads.
3. **IMPORTANT:** on the first screen of the installer, tick the checkbox at the
   bottom that says **"Add python.exe to PATH"**. Then click **Install Now**.
4. When it says "Setup was successful", close the installer.

## Step 2 — Put the app on the computer

1. Copy the whole app folder (the one containing `start_app.bat` and this guide)
   onto the computer — for example to **`C:\InvoiceApprovals`**.
   Copying from a USB stick, a downloaded zip (right-click → **Extract All**),
   or your shared drive all work fine.

## Step 3 — Allow coworkers to reach the app (one time)

1. Open the app folder.
2. **Right-click** `setup_firewall.bat` and choose **Run as administrator**.
3. Click **Yes** if Windows asks for permission. A black window will say
   "Done!". Press any key to close it.

## Step 4 — Set your password and the app's address

1. In the app folder, **right-click `config.py` → Open with → Notepad**.
2. Change `ADMIN_PASSWORD = "change-me"` to a password only you know, keeping
   the quotes. Example: `ADMIN_PASSWORD = "Purple-Tiger-Basket-42"`
3. Find your computer's name: press the **Windows key**, type **"about"**,
   open **About your PC**, and look for **Device name** (e.g. `AP-DESKTOP`).
4. Set the address line using that name, keeping the quotes:
   `BASE_URL = "http://AP-DESKTOP:8000"`
5. Save the file (**Ctrl+S**) and close Notepad.

## Step 5 — Start the app

1. Double-click **`start_app.bat`**.
2. The first run takes a minute or two ("First-time setup..."). After that it
   says **"Invoice Approvals is running"**.
3. **Leave the black window open** — that window *is* the app. Minimizing is fine;
   closing it stops the app.
4. Open your browser and go to **http://localhost:8000** — you should see the
   login page. Log in with your new password.

**Test from another computer:** on a coworker's PC, browse to
`http://YOUR-PC-NAME:8000` (the address from Step 4). If the login page
appears, everything works.

## Step 6 — Make it start automatically (recommended)

So the app comes back by itself after a restart:

1. Right-click `start_app.bat` → **Show more options** (Windows 11) →
   **Create shortcut**.
2. Press **Windows key + R**, type `shell:startup`, press Enter. A folder opens.
3. Drag the shortcut you just made into that folder. Done — the app now starts
   whenever you log in to this computer.

Also stop the computer from sleeping (a sleeping PC = dead approval links):

1. Press the **Windows key**, type **"power"**, open **Power & sleep settings**
   (or "Power, sleep & battery settings").
2. Under **Sleep**, set "When plugged in, put my device to sleep after" to
   **Never**. (The *screen* turning off is fine — only sleep breaks the app.)

**If the app computer is a laptop**, two extra things:

1. Closing the lid puts a laptop to sleep even with the setting above. Press
   the **Windows key**, type **"lid"**, open **"Change what closing the lid
   does"**, and set **When I close the lid → Do nothing** (in the "Plugged in"
   column). Keep the laptop plugged in.
2. A laptop that leaves the office takes the app with it — approval links stop
   working the moment it's unplugged from the network or carried home. If this
   laptop travels, seriously consider running the app on a desktop PC that
   never leaves the building instead.

## Step 7 — Automatic backup to OneDrive (recommended)

The app can copy every invoice and all approval records into a OneDrive folder
**automatically, every time something changes**. If the computer ever dies,
everything is safe in OneDrive. Set it up once:

1. On the app computer, make sure OneDrive is signed in (the cloud icon near
   the clock). In File Explorer, open the OneDrive folder where you want the
   backups (for example `OneDrive - Urban Accessories\Anthony\Anthony\AI`) and
   create a new folder inside it called **Invoice Approvals Backup**.
2. Hold **Shift** and right-click that new folder, then choose **Copy as path**.
3. Open `config.py` in Notepad and find the `BACKUP_DIR` line. Paste the path
   between the quotes, keeping the small `r` and the quotes. It should look like:
   `BACKUP_DIR = r"C:\Users\anthony\OneDrive - Urban Accessories\Anthony\Anthony\AI\Invoice Approvals Backup"`
   (If pasting added extra quotes so you see `r""C:\...""`, delete the doubles
   so there's exactly one quote on each side.)
4. Save the file, close the app's black window, and double-click
   `start_app.bat` again.
5. **Check it works:** send yourself a test invoice, then look in the OneDrive
   folder — you should see `invoices.db` and an `uploads` folder appear with
   OneDrive's little cloud/check icons.

Two things to know:

- Use the path **as it appears on the app computer** — OneDrive paths look
  different on different computers.
- Deleting an invoice in the app does **not** delete its copy in the backup
  folder. That's on purpose (it protects you from mistakes); you can tidy the
  backup folder by hand whenever you like.

---

## If something goes wrong

| Problem | Fix |
|---|---|
| "Python is not installed" when starting | Redo Step 1 and make sure you ticked **Add python.exe to PATH**, then restart the computer. |
| Coworkers can't open approval links | Is the black window still open on the app computer? Is the PC awake? Did you run Step 3? Are they on the office network? |
| You forgot the password | Open `config.py` in Notepad, read (or change) `ADMIN_PASSWORD`, then close and re-run `start_app.bat`. |
| The backup folder stays empty | Check that the `BACKUP_DIR` path in `config.py` exactly matches the folder's "Copy as path" value on the app computer, that OneDrive is signed in and running there, and that you restarted the app after editing. Then send a test invoice. |
| The app computer was replaced | Install on the new PC (Steps 1–6). Then restore from your OneDrive backup: copy `invoices.db` into the app's `instance` folder and the backup's `uploads` contents into the app's `uploads` folder. Update `BASE_URL` to the new PC's name — old emailed links keep the old PC name, so re-send anything still pending. |
