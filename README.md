# 🚌 BusTracker: Naryn buses on one map

A Django website that shows where Naryn's buses are right now. You can find a route by number or stop, see when
the next bus reaches a stop, and pin useful places for everyone. It works on phones and computers.

| Who | What they can do |
| --- | --- |
| **Guest** | See routes and moving buses on the map; click a stop for arrival times ("5 min · 06 KG 101 NRN · 1.6 km"); follow a bus; Locate me; browse routes and marks |
| **User** | + add marks by clicking the map, and edit or delete **their own**; see their marks and daily limit on the profile |
| **Driver** | + share their bus's live position from the phone on `/driver/` |
| **Admin** | + edit any mark; create and edit routes on the map; manage buses (assign drivers) and mark categories |

## How to run

You need Python 3.10+ (on Windows, tick "Add Python to PATH" during installation).
Open a terminal in the folder with `manage.py`:

```bash
python -m venv venv
venv\Scripts\activate             # Windows (macOS / Linux: source venv/bin/activate)
pip install -r requirements.txt
python manage.py migrate
python manage.py load_demo        # real Naryn routes + demo buses, users and marks
python manage.py runserver
```

Open http://127.0.0.1:8000 · Stop the server with `Ctrl+C`.
Next time you only need to activate `venv` and run `python manage.py runserver`.

| Role | Username / password |
| --- | --- |
| User | `aibek` / `demo12345` (or sign up) |
| Driver | `driver` / `demo12345`, assigned to bus `06 KG 101 NRN` on route 1 |
| Admin | `admin` / `admin12345` |

### Settings (environment variables)

| Variable | Default | Meaning |
| --- | --- | --- |
| `LOCATION_SOURCE` | `mock` | `mock`: simulated buses drive along their routes. `gps`: buses are where their drivers' phones last reported (offline after 2 min). |
| `DJANGO_DEBUG` | `1` | Set `0` in production |
| `DJANGO_SECRET_KEY` | a development key | Set a real secret in production |
| `DJANGO_ALLOWED_HOSTS` | any host while `DJANGO_DEBUG=1` | Comma-separated host names, needed when `DJANGO_DEBUG=0` |
| `DJANGO_BEHIND_HTTPS_PROXY` | `1` while `DJANGO_DEBUG=1` | Trust the proxy's `X-Forwarded-Proto` header (needed behind an HTTPS tunnel or proxy) |
| `DJANGO_CSRF_TRUSTED_ORIGINS` | empty | Extra `https://…` origins allowed to post forms, if a proxy changes the host name |

To try real GPS locally, run with `LOCATION_SOURCE=gps`, log in as `driver` on `localhost`, open `/driver/` and
press **Start sharing**. Browsers only give a location over HTTPS or on `localhost`. In Chrome DevTools → More
tools → **Sensors** you can set a fake position inside Naryn.

### Open on a phone

Phones only give a website their location (driver page, **Locate me**) over **HTTPS**. Opening the laptop's
`http://<laptop-ip>:8000` works for looking around, but the phone will refuse to share its location.
For location, give the laptop server a temporary HTTPS address with a free Cloudflare tunnel:

```bash
winget install --id Cloudflare.cloudflared       # once (Windows); macOS: brew install cloudflared
python manage.py runserver                       # terminal 1
cloudflared tunnel --url http://localhost:8000   # terminal 2: prints https://<random>.trycloudflare.com
```

Open the printed `https://….trycloudflare.com` address on the phone, from any network. While the tunnel runs
**anyone with the link can open the site**, so change the demo passwords first and stop the tunnel (`Ctrl+C`)
after the demo. Without a tunnel, on Android you can use Chrome's `chrome://flags` → "Insecure origins treated as
secure" with `http://<laptop-ip>:8000` (phone and laptop on the same Wi-Fi).

### Tests

```bash
python manage.py test transit     # 167 tests
```

GitHub Actions runs the tests and `makemigrations --check` on every pull request (`.github/workflows/tests.yml`),
and `main` only accepts pull requests that pass and have a teammate's approval.

## Structure

```
config/                     settings (from environment variables) and root URLs
transit/
  models.py                 Route, Stop, RouteStop, Bus (+ driver), BusPosition, MarkCategory, Mark
  forms.py                  SignUpForm, MarkForm, RouteForm, BusForm, MarkCategoryForm
  views/                    one module per feature: map, api, marks, routes, buses, categories, driver, profile, auth
  services/
    location.py             LocationProvider (abstract) → MockProvider, DriverGPSProvider
    __init__.py             make_location_provider(): picks the provider from LOCATION_SOURCE
    tracking.py             BusTrackingService: rules for positions sent by drivers
    eta.py                  ETACalculator: arrival times at a stop
    routes.py               RouteService (save a route with its stops), summarize() (live counts, stop diagram)
    marks.py                MarkService: rules for marks
    geo.py                  distance_m(), Polyline (length, point at a fraction, locate a point on the line)
  templatetags/transit_ui.py  {% icon %}, category colours and icons
  templates/, static/       pages, style.css (design system), driver.js
  fixtures/naryn.json       real Naryn routes
  management/commands/load_demo.py
  tests/                    one test file per feature; base.py holds the shared test data
docs/
  models.md, er-diagram.drawio   models, relationships, ER diagram
  report/                   report sections (see below)
```

### JSON API

| Method and URL | Returns |
| --- | --- |
| `GET /api/routes/?q=` | routes with `buses_live`, `buses_offline`, `stops` |
| `GET /api/routes/<id>/` | a route's line and its stops (with ids) |
| `GET /api/routes/<id>/buses/` | positions of the route's buses (`online`, `source`) |
| `GET /api/routes/<id>/stops/<stop_id>/eta/` | the next buses at a stop, soonest first |
| `GET /api/marks/?category=` | marks, with `can_edit` for the current user |
| `POST /api/buses/<id>/position/` | a driver sends `{"lat", "lng"}`: 201, or 400 / 401 / 403 with `{"error": …}` |

## Where the OOP is

| Principle | Where | Report section |
| --- | --- | --- |
| Abstraction | `LocationProvider` (abstract `get_position()`), `BusLocation`; services such as `ETACalculator` and `BusTrackingService` hide how things are worked out | [abstraction-polymorphism.md](docs/report/abstraction-polymorphism.md) |
| Polymorphism | `MockProvider` and `DriverGPSProvider` answer the same calls differently; the map API, `summarize()` and `ETACalculator` never know which one they hold | [abstraction-polymorphism.md](docs/report/abstraction-polymorphism.md) |
| Inheritance | abstract `TimeStampedModel` → `Route`, `Stop`, `Bus`, `Mark`; the provider family; our forms, command and tests extend Django classes | [inheritance-models.md](docs/report/inheritance-models.md) |
| Encapsulation | `Polyline` hides the geometry; `MarkService` holds the mark rules behind private checks; `Mark.can_edit()` | [encapsulation-ui.md](docs/report/encapsulation-ui.md) |

## Business rules

1. Marks, route points and driver positions must be inside the city.
2. At most 10 marks per user per day.
3. A user can't place a mark of the same category within 20 m of one of their own marks.
4. Only the author or an admin can edit or delete a mark.
5. A route line has at least 2 points.
6. One driver drives at most one bus (enforced by the database).
7. Only a bus's assigned driver can send its position, and a jump faster than 120 km/h since the last point is rejected.
8. A bus whose last GPS point is older than 2 minutes is shown as offline.
9. A mark category that still has marks can't be deleted.

## Routes and the route editor

An admin opens **+ Route** or edits a route:

- **Line mode:** click along the streets in the order the bus drives.
  - Click a point to select it. With one point selected, new clicks continue the line from there; from the first point, the line grows backwards.
  - Select several points (or two points, then **Select all between**) and **Delete selected**.
  - **Reverse** flips the direction, and **Undo** takes back any change.
  - Drag points to move them.
- **Stops mode:** click where a stop is and type its name. Drag stops to move them, and use ↑ ↓ to change their order.

The line is stored in `Route.path` (JSON `[[lat, lng], ...]`) and the stops in `Stop` + `RouteStop` (with order).

The real routes live in `transit/fixtures/naryn.json`. After editing them, export again:

```bash
python manage.py dumpdata transit.route transit.stop transit.routestop --indent 2 -o transit/fixtures/naryn.json
```

**Known gap:** the Naryn routes don't have their stops yet, so stop arrival times need stops to be added in the
editor and exported as above. OpenStreetMap has no bus routes and almost no named stops for Naryn, so the names
have to come from local knowledge.

## Team

| | GitHub | Led |
| --- | --- | --- |
| Zhanbol | [@zhanbol1](https://github.com/zhanbol1) | repo and CI, services and JSON API (position API, ETA), profile, routes page, log in / sign up |
| Maahnoor Rajan | [@MaahnoorRajan](https://github.com/MaahnoorRajan) | layout and design system, map page, driver page, route editor |
| Aitunuk | [@xaxa119](https://github.com/xaxa119) | models and migrations, bus and category admin, error pages, marks page, Naryn data |

After the first commit (the starting demo), every change went through a pull request reviewed by another team
member. The history keeps each person's commits (merge commits, no squashing).

## Notes for production

- **HTTPS:** phones only share GPS from HTTPS pages, so the driver page needs a real certificate.
- **Map tiles:** they come from OpenStreetMap's servers, whose [tile usage policy](https://operations.osmfoundation.org/policies/tiles/) is fine for a student project but not for heavy traffic.
- **Environment:** set `DJANGO_DEBUG=0`, `DJANGO_SECRET_KEY` and `DJANGO_ALLOWED_HOSTS`.
