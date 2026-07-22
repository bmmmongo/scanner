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

```
scanner/
├── run.py                  dev entry point — the only file that starts a server
├── requirements.txt
├── pytest.ini
├── .gitignore              occupancy.db is ignored — never commit real data
├── README.md
│
├── occupancy/              the application package
│   ├── __init__.py         create_app() — the app factory
│   ├── config.py           paths + settings, all in one place
│   ├── db.py               SQLite connections, schema init, demo seed
│   ├── taps.py             domain logic — record_tap(), enroll(), current_state()
│   ├── routes.py           HTTP routes (Blueprint)
│   ├── templates/
│   │   ├── base.html       shared shell
│   │   ├── board.html      the presence board
│   │   └── enroll.html     card enrollment form
│   └── static/
│       ├── board.css       styles for both pages
│       └── board.js        polls /api/state, renders, handles taps
│
├── sql/
│   ├── schema.sql          people, cards, events
│   └── reports.sql         "who's in now" + "hours this week" queries
│
├── hardware/
│   └── reader.py           the Pi daemon — runs on the Pi only
│
└── tests/
    └── test_taps.py        toggle logic, occupancy, enrollment
```

Each layer only knows about the one below it:

```
routes.py  ──>  taps.py  ──>  db.py  ──>  SQLite
(HTTP)          (logic)       (storage)
```

`taps.py` imports no Flask at all — that's deliberate, and it's what lets the Pi
daemon reuse the logic without dragging a web server onto the device. Both
`routes.py` and `hardware/reader.py` are just callers of `record_tap()`.

Who owns what, for parallel work:

| Dev | Folders |
|-----|---------|
| Dev1 — hardware & reader | `hardware/`, `occupancy/taps.py` |
| Dev2 — dashboard & UX    | `occupancy/templates/`, `occupancy/static/` |
| Dev3 — data & infra      | `sql/`, `occupancy/db.py`, `occupancy/config.py` |

`routes.py` is the only shared seam, and it's ~40 lines.

**People are kept separate from cards** (`sql/schema.sql`) so a lost or reissued
card never splits someone's history.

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
