# Presence Board — hardware-free MVP

A building occupancy tracker you can run and demo on any laptop, with **no Pi and
no RFID reader**. An on-screen "virtual reader" stands in for the physical card
reader. When the hardware arrives, you add one small daemon and change nothing else.

## Why this works without hardware

Every tap in the system — real or simulated — goes through one function:

```
record_tap(card_uid)   # look up person, toggle IN/OUT, write an event
```

The on-screen badges call it now; the real reader daemon will call it later.
The database, dashboard, enrollment, and in/out logic don't know or care where
the tap came from. That single seam is what lets you build and demo the whole
thing today.

## Run it

```bash
python -m venv .venv
.venv\Scripts\activate          # Windows;  source .venv/bin/activate elsewhere
pip install -r requirements.txt
python run.py
# open http://localhost:5000
```

First run creates `occupancy.db` at the project root and seeds five people with
test cards. Delete that file to reset to a clean slate.

Run the tests with `pytest` from the project root.

## Windows setup — read this first

**Keep the project out of `Documents`, `Desktop`, and `Pictures`.** Put it
somewhere plain and local, e.g. `C:\dev\scanner`.

Running from `Documents` fails on a fresh start with:

```
sqlite3.OperationalError: unable to open database file
```

Nothing is wrong with the code or the database. On a first run SQLite has to
*create* `occupancy.db` (plus its journal sidecar files), and Windows blocks the
write. Two things in those folders cause it, and both are invisible until you hit
them:

- **Controlled folder access** — Windows Security's ransomware protection guards
  `Documents`/`Desktop`/`Pictures` and blocks writes from apps it doesn't
  recognise. A bare `python.exe` is exactly that. Reads still work, so only
  writes fail. Check: Windows Security → Virus & threat protection → Ransomware
  protection (its Block history will name `python.exe`).
- **OneDrive sync** — `Documents` is usually synced. OneDrive holds files as
  cloud placeholders and locks them mid-sync; SQLite needs stable exclusive file
  handles and won't tolerate it. Check: a cloud icon on the folder.

SQLite can't see *why* the OS refused, so it reports the same vague message
either way — which is what makes this a time sink to diagnose.

A local folder like `C:\dev` is neither protected nor synced, so both causes
disappear. Do this for Git repos and Docker volume mounts too; the same trap
catches those.

## What's here

Organised **by feature**. Each feature folder holds everything that feature
needs — its routes, its logic, its templates — so a change lands in one place.

```
scanner/
├── run.py                        dev entry point — the only file that starts a server
├── requirements.txt
├── pytest.ini
├── .gitignore                    occupancy.db is ignored — never commit real data
├── README.md
│
├── occupancy/
│   ├── __init__.py               create_app() + the `features` list
│   │
│   ├── core/                     shared — belongs to no feature
│   │   ├── config.py             paths and settings
│   │   ├── db.py                 connections, schema init, seed, migrations
│   │   └── sql/
│   │       ├── schema.sql        people, cards, events
│   │       └── reports.sql       "who's in now" + "hours this week"
│   │
│   ├── board/                    FEATURE: the presence board
│   │   ├── __init__.py           exposes the blueprint
│   │   ├── routes.py             /, /enroll, /api/*
│   │   ├── service.py            record_tap(), enroll(), current_state()
│   │   └── templates/board/
│   │       ├── index.html        the board
│   │       └── enroll.html       card enrollment form
│   │
│   ├── admin/                    FEATURE: managing people
│   │   ├── __init__.py           exposes the blueprint
│   │   ├── routes.py             everything under /admin
│   │   ├── service.py            rename, deactivate, reissue cards, delete
│   │   └── templates/admin/
│   │       └── index.html        manage people
│   │
│   ├── templates/
│   │   └── base.html             the shell both features extend
│   └── static/
│       ├── css/board.css
│       └── js/board.js
│
├── hardware/
│   └── reader.py                 the Pi daemon — runs on the Pi only
│
└── tests/
    ├── test_taps.py              toggle logic, occupancy, enrollment
    └── test_people.py            rename, leavers, card reissue, deletion
```

### The two rules that keep this clean

**Features depend on core. Core never depends on a feature.** `core/` holds the
database and settings; `board/` and `admin/` both use it. If core ever needed to
import from a feature, the thing it wanted belongs in core.

**Features don't import each other.** `admin/` and `board/` are independent —
neither imports the other. If two features need the same code, it moves to
`core/`. This is what makes a feature deletable: remove the folder, remove its
line from `features`, and nothing else breaks.

Inside a feature the layering still holds, it's just no longer spelled out by
the folders:

```
routes.py  ──>  service.py  ──>  core/db.py  ──>  SQLite
(HTTP)          (logic)          (storage)
```

Every `service.py` imports no Flask. That's deliberate and load-bearing:
`hardware/reader.py` imports `record_tap()` from `board/service.py` to get the
tap logic without dragging a web server onto the Pi.

### Adding a feature

Say a `/history` audit view:

1. `mkdir occupancy/history/` with `routes.py`, `service.py`,
   `templates/history/index.html`, and an `__init__.py` doing
   `from .routes import bp`
2. add `history_bp` to `features` in `occupancy/__init__.py`

That's it — one new folder, one line. Nothing else in the project changes, and
everything about the feature is in one place. Any new SQL goes in
`core/sql/` only if another feature needs it too; otherwise keep it local.

### Who owns what, for parallel work

| Dev | Folders |
|-----|---------|
| Dev1 — hardware & reader | `hardware/`, `board/service.py` |
| Dev2 — dashboard & UX    | `board/templates/`, `occupancy/static/`, `occupancy/templates/` |
| Dev3 — data & admin      | `occupancy/core/`, `admin/` |

Feature folders mean fewer merge conflicts than the old layout: two devs on
different features now touch entirely separate directories.

**People are kept separate from cards** (`core/sql/schema.sql`) so a lost or
reissued card never splits someone's history.
## Demo script (2 minutes)

1. Open the board on the projector — "nobody's in."
2. Tap a few badges — names light up in **Who's in now**, the count rises, taps
   appear in the feed. This is the core loop: tap → in/out → live occupancy.
3. Tap someone a second time — they sign out, the count drops. One reader, toggle
   logic, no separate "exit" needed for the MVP.
4. Open `/enroll`, add a new card, tap it — show that onboarding a person is a
   30-second task.
5. Close on the point: **the only thing missing is the physical reader.**
   Everything shown is the real system; the Pi just becomes a fourth way to call
   the same tap function.

## When the hardware arrives

`hardware/reader.py` is already written — it's the daemon, and it calls the exact
`record_tap()` the web badges call. It needs the Pi to run:

```bash
sudo raspi-config nonint do_spi 0 && sudo reboot
pip install rpi-lgpio spidev mfrc522
# rpi-lgpio, NOT RPi.GPIO — the Pi 5's RP1 chip broke the old library.
# Don't install both; they conflict.

python -m hardware.reader        # from the project root
```

Wiring (3.3V, never 5V): `SDA→pin 24, SCK→23, MOSI→19, MISO→21, GND→6, RST→22,
3.3V→1`. IRQ stays unconnected.

Run it as a module (`python -m hardware.reader`), not as a file path — that puts
the project root on the import path so `occupancy` resolves.

No change to the schema, the dashboard, or the logic. The virtual reader can stay
as a handy test/override tool even after the real one is wired in.

## Note for the demo

Seeded names and card UIDs are fictional test data. Before tracking real people,
add the privacy/GDPR notice and data-minimisation pass from the Sprint 3 backlog.
