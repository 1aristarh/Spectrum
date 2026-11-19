# Spectrum: questions answered and decisions made

Course project "Курсова работа" for **Web програмиране** (TU-Sofia, Plovdiv branch) and a personal portfolio project.
Moodle assignment: "Web базирано приложение на тема по избор". Due **2026-12-11 23:59**. No description or grading
criteria are published in Moodle (check the forum "Обявления" / ask the lecturer). Solo work, defended live.

## Idea
A modern site that merges public phone info: iFixit repairability, DXOMARK camera and display scores, specs,
360° views. Users review phones and attach images. Admin posts to the front page and moderates. No ads, a donations
page, data updates itself daily.

## Course and delivery
- Python is allowed. Language of the code and this file: English. Interface: Bulgarian and English.
- Deliverables: working site (demoed live) plus a protocol, a "Курсова работа" document instead of "Протокол X",
  no length limit.
- Run locally first; deploy only if time remains (budget 0 лв, free hosting).
- Wants it done fairly fast. Author has no frontend-framework experience, so main concepts get explained as we go.

## Stack
- **Python 3.14** (venv in `.venv`; moved down from 3.15 because `onnxruntime`, needed by the NSFW model, has no 3.15 wheels yet), **Flask + Jinja2**, **SQLAlchemy ORM**, **SQLite**,
  Flask-Migrate (Alembic) for schema changes.
- Frontend: **HTMX + Alpine.js + Tailwind CSS**. Goals: animations, fluidity, lightness, no SPA build step.
  Desktop, tablet and mobile. Light and dark mode. Clean, modern, Apple-like look.
- Flask-Login, Flask-Limiter (rate limiting), Flask-Babel (bg/en), Authlib (Google login), APScheduler.
- Site name: **Spectrum**. Repo name: `Spectrum`.
- Tests only for important things (catalog, auth, bans, moderation, updater).

## Data sources (spike results, see `spike/FINDINGS.md`)
| Data | Source | Notes |
|---|---|---|
| Repairability | iFixit official API | some phones have no score |
| Camera / display scores | DXOMARK `/smartphones/` | data embedded in the HTML; allowed by robots.txt; link back to source |
| Specs | **GSMArena** (full specs, ~50 fields) + **Wikidata** (a few fields) | GSMArena search is behind a CAPTCHA, so we read brand listings and phone pages slowly (3 s apart, 40 phones/day), and stop for the day if a challenge page appears. Never bypassed. |
| 360° view | **link** to PhoneArena | PhoneArena blocks scrapers (Cloudflare 403) and sends X-Frame-Options SAMEORIGIN, so no iframe and no scraping |
| Personal score | entered by the admin | shown on each phone |

- Last 6-7 years of phones, all available, loaded dynamically (infinite scroll). No prices.
- **A missing score is simply not shown** (iFixit and DXOMARK alike): no "new" label, no placeholder tile. Compare 2-3 phones. No charts needed. A Sources page lists all links.
- Many spec fields, grouped and laid out nicely.
- We do not bypass any bot protection.

## Automatic updates
- Daily, in-process scheduler (APScheduler). On failure retry up to 3 times with growing delays, else try the next day.
- New phones are added automatically. No price or change history. No "last updated" shown.

## Users
- Email + password and Google login. Email confirmation with a free SMTP and a code. Password reset.
- Roles: user and admin (only the author is admin). Profile: name, avatar, reviews, favorite phones list.
- Public browsing without an account. Reviews, images and favorites need login.
- Protection: rate limiting plus CAPTCHA (free one, e.g. Cloudflare Turnstile / hCaptcha).

## Reviews and images
- Per-category star ratings (camera, battery, display, performance, value) and text. One review per user per phone,
  editable and deletable. Likes and replies. Reporting.
- Up to **3 images, 2 MB each**. Stored on local disk (free). A **local NSFW model** checks images (Google Vision needs a
  card, rejected). Unsafe image: not uploaded.
- Text goes through a profanity check before publishing. No admin pre-approval.

## Admin panel
- Separate address, no 2FA. Front-page posts (Markdown, image optional, no drafts). Action log.
- **Auto-flagging:** a user is flagged (private note, never an automatic ban) at 3 swearing attempts, 2 link attempts or 3
  reports received. Swearing and links are blocked when posting and counted. Rudeness alone is not tracked or reportable
  (report reasons: spam, swearing, link, other). Thresholds live in `spectrum/strikes.py`.
- **Admin works with people, not review text.** The Users tab opens on "Needs attention": only users who are flagged,
  reported or warned (filters: flagged / reported / warned / banned), with strike counts and a report-reason breakdown.
  Clean users appear only when searched for. There is no reviews/reports queue in the admin panel.
- **Users are never listed.** Only the admin sees a user list. Other users are found only through search (2+ characters,
  name prefix, banned users hidden) and open a public profile with their reviews.
- Moderation: ban by account and by IP, permanent, flags (internal notes), warnings (visible to the user, no limit).
- **IP handling:** raw IPs are never stored. A salted hash is stored so IP bans still work (decided to resolve
  "ban by IP" vs "do not store IPs"). Short privacy policy page needed.

## Donations
- Page with a **Revolut QR** (real). No progress goal. No ads, minimal tracking, no paid accounts.

## Open items
- Moodle assignment text and grading criteria are empty: check the forum or ask the lecturer.
- Wikidata field coverage still to be measured. DXOMARK/Wikidata name matching to be designed.
- Hosting: PythonAnywhere free tier restricts outbound requests (affects the updater). Decide at the end.

## Phone photos
- DXOMARK's pictures turned out to be close-ups and crops, inconsistent and low quality, so they are **not used**.
- Photo = the first press picture from the phone's GSMArena "more pictures" page: one consistent style (front, back and
  side on white, about 700 px tall). The main 160x212 thumbnail was rejected as too small.
- The updater's `images` step downloads each photo once, flood-fills the white that touches the edge (white inside the
  phone is kept), drops stray specks such as watermark letters, crops, and stores a transparent WebP copy in
  `instance/phone_images/` (served at `/img/phone/<file>`, cached for a year). We never hotlink third-party photos.
- Phones with no GSMArena photo show a placeholder with the brand initials.
- Rights note: GSMArena's composites carry a small GSMArena watermark and belong to them. Fine for a course demo; if the
  site goes public, ask GSMArena for permission or switch to manufacturer press images.
- Name matching keeps '+' ('Galaxy S23+' is not 'Galaxy S23'); this fixed phones that could have got the wrong model's data.

## Rule: irreversible actions ask first
Any action that cannot be undone (ban, sending a warning, dismissing reports, deleting a review or post, sending a report)
must show the in-page confirmation dialog: put `data-confirm="question" data-confirm-ok="Label"` (and `data-danger` for
destructive ones) on its `<form>`. `tests/test_confirmations.py` fails if one is missing or a native `confirm()` is used.

## Findings after building the importers
- DXOMARK is the phone list: 396 phones since 2019 in one request (names, images, dates, camera/display/selfie scores).
- Wikidata matched only 13 of 396 phones and has few fields, so GSMArena was added as the main spec source (live test: 7 of 8 phones matched, ~50 fields each).
- iFixit has no score for many phones, especially 2026 models and some Samsung ones. Shown as "new".
- **NSFW check:** project moved to Python 3.14 so NudeNet (onnxruntime, CPU, free, no account) runs locally. If the
  model can't load, uploads are refused (fail closed).

## Progress
- [x] Data source spike
- [x] Skeleton: app factory, models, catalog with infinite scroll, phone page, sample data, tests
- [x] DXOMARK + Wikidata + iFixit importers, daily updater with retries, APScheduler (`SCHEDULER=1`), `flask update-data`
- [x] Backend rules with tests: IP-hash bans, text/image moderation, review rules, admin actions (ban/warn/flag/log)
- [x] GSMArena importer (listings -> phone pages), NudeNet image checker on Python 3.14
- [x] Frontend mockup (clickable HTML) **approved by the author**; real UI is ported from it (same CSS tokens/layout)
- [x] Auth (email code, reset, Google when keys are set), profiles, favorites, CSRF, rate limits
- [x] Reviews with photos, likes, replies, reports; NSFW check on upload
- [x] Admin panel (users needing attention, front-page posts, log); first admin via `flask create-admin`
- [x] Compare, sources, donations, privacy page; EN/BG for the main UI (auth/review/admin text is English only so far)
- [ ] Protocol document, optional deploy
