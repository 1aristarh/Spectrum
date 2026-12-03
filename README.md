# Spectrum

Phone data in one place: specs (GSMArena, Wikidata), repairability (iFixit), camera and display scores (DXOMARK),
user reviews with photos. No ads. Flask + SQLAlchemy + SQLite, HTMX on the front. Decisions: `docs/DECISIONS.md`.
Approved UI mockup: `docs/mockups/spectrum-mockup.html`.

## Run it locally (Python 3.14)
```
py -3.14 -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
copy .env.example .env            # then fill in SECRET_KEY and IP_HASH_SALT with long random strings
set FLASK_APP=spectrum
.venv\Scripts\flask db upgrade     # create the database
.venv\Scripts\flask update-data    # fetch phones (DXOMARK, Wikidata, GSMArena, iFixit); slow on purpose, safe to re-run
.venv\Scripts\flask create-admin YOURNAME you@example.com
.venv\Scripts\flask run
```
Open http://127.0.0.1:5000. The admin panel is at `/admin/` (change the address with `ADMIN_PATH` in `.env`).
Set `SCHEDULER=1` to refresh the data automatically every day at 03:00.

## Public for a day (demo or defense)
One click: double-click `start.bat` (needs the setup below done once). Closing its window switches the site off.

```
winget install Cloudflare.cloudflared      # once, free, no account; open a new terminal afterwards
set FLASK_APP=spectrum
.venv\Scripts\flask share                  # ON: prints a https://....trycloudflare.com address
```
The site keeps running on your PC and the address is a temporary tunnel to it. **OFF:** press Ctrl+C, or do nothing: it
switches itself off at the end of today (`--hours 3` for a shorter window). A new run gives a new address.
Needs real `SECRET_KEY` and `IP_HASH_SALT` in `.env` (it refuses to start otherwise). Visitor IPs for bans and rate limits
come from Cloudflare's `CF-Connecting-IP` header. Your PC must stay on and awake while it is public. Consider changing
`ADMIN_PATH` first, since the admin login is then reachable from the internet.

## Optional services (all free; the site works without them)
| Setting in `.env` | What it enables |
|---|---|
| `MAIL_*` | real emails for the 6-digit codes (without it the code is printed in the server log) |
| `GOOGLE_CLIENT_ID/SECRET` | "Continue with Google" |
| `TURNSTILE_SITEKEY/SECRET` | Cloudflare Turnstile CAPTCHA on sign up and sign in |
| `REVOLUT_TAG` and `spectrum/static/img/revolut-qr.png` | the donation page |

## Tests
`.venv\Scripts\python -m pytest -q` (the image-safety test loads the real NudeNet model).

## Data etiquette
GSMArena and DXOMARK are read slowly and cached. If GSMArena shows a bot challenge the importer stops for the day;
it never tries to get around it. PhoneArena is only linked to (360° views), never scraped.
