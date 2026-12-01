# Encapsulation and the user interface

*Section by Maahnoor (frontend lead). Code: `transit/services/`, `transit/models.py`, `transit/templates/`,
`transit/static/transit/`.*

## Encapsulation

Encapsulation means an object keeps its data and the rules about that data together, and other code uses it only
through a few clear methods. In BusTracker we applied it in three places where getting the details wrong would be
easy.

### `Polyline`: the maths of a route line

A route line is stored as a list of `[lat, lng]` points. Several features need to measure along it:
- moving a simulated bus;
- placing a bus or stop on the line;
- measuring how far a bus still has to drive.

`Polyline` (`services/geo.py`) keeps the points and the length of each segment to itself:

```python
class Polyline:
    def __init__(self, points):
        if len(points) < 2:
            raise ValueError("Polyline needs at least 2 points")
        self.points = [(float(p[0]), float(p[1])) for p in points]
        self._segments = [distance_m(*self.points[i], *self.points[i + 1]) for i in range(len(self.points) - 1)]

    @property
    def length_m(self): ...
    def point_at(self, fraction): ...   # point at 0..1 of the way along the line
    def locate(self, lat, lng): ...      # metres along the line to the closest point
```

- The constructor refuses an invalid line, so a `Polyline` object is always usable.
- `_segments` (leading underscore = internal) is computed once; callers never touch it.
- The rest of the code asks three questions: how long, where is 40 % of the way, how far along is this point. It
  never does haversine or projection maths itself. When we added `locate()` for arrival times, nothing that already
  used `Polyline` had to change.

### Services that own the business rules

Rules about marks live in `MarkService` (`services/marks.py`), not in the views or the forms:

```python
class MarkService:
    DAILY_LIMIT = 10          # rule 1: at most 10 marks per day
    DUPLICATE_RADIUS_M = 20   # rule 2: no own mark of the same category within 20 m

    def create(self, mark):
        ...
        self._check_daily_limit()
        mark.full_clean()          # rule 3: point must be inside the city (Mark.clean)
        self._check_duplicate(mark)
        mark.save()
```

- The checks are private helpers (`_check_daily_limit`, `_check_duplicate`). The only way to create, change or
  delete a mark is `create` / `update` / `delete`, so a mark can't be saved without its rules being checked.
- The limits are named constants in one place. The profile page shows "N of 10 left today" through the public
  `marks_left_today()`, so the page and the rule can't disagree.
- `BusTrackingService` does the same for GPS points (see the abstraction section), and
  `RouteService.save` saves a route and its ordered stops in one database transaction.

### Rules on the model itself

"Who may edit this mark?" is answered by the mark:

```python
def can_edit(self, user):
    return user.is_authenticated and (user == self.owner or user.is_staff)
```

The views, the JSON API (`can_edit` in `/api/marks/`, which decides whether the map shows an Edit link) and
`MarkService` all ask `mark.can_edit(user)`. Nobody repeats the condition.

Encapsulation also helped on the front end:
- the `{% icon "bus" %}` template tag hides the SVG markup;
- `{% category_tile %}` hides how a category gets its colour and icon;
- colours are CSS variables (`--ink`, `--yellow`, `--cat`), so pages use names, not hex codes.

## The user interface

### Design system

We redesigned the site from mockups for the map (desktop and phone), routes, marks and log-in pages:
- warm paper background, deep green for text and primary buttons, and a yellow accent;
- **Archivo Expanded** for headings and **Onest** for text;
- pill-shaped buttons and filters, rounded cards, and simple line icons.

All of it is defined once in `style.css` and the `transit_ui` template tags, so every page, including the admin
pages, uses the same pieces.

### Pages for each kind of user

- **Everyone:**
  - the **map**: route cards with live bus counts, buses that move, click a stop for "5 min · 06 KG 101 ABC · 1.6 km", follow a bus, Locate me;
  - **Routes**: each route as a metro-style diagram with live buses as dots;
  - **Marks**: filter chips with counts, colour-coded categories, Show on map.
- **Signed-in users:** add a mark by clicking the map; the profile shows their marks and daily limit.
- **Drivers:** a phone-first page with big Start/Stop buttons that sends the GPS position every 5 seconds, and
  explains every error (permission denied, no signal, no internet).
- **Admins:**
  - bus and category pages;
  - a route editor: drag points and stops, select several points to delete them, continue the line from any point, reverse, and undo any change.

### Phones

Below 768 px the top menu becomes a **tab bar** at the bottom (Map, Routes, Marks, Me), and the rest of the
menu is on the profile page. On the map page the side panel splits into a floating search card and a
bottom sheet with route chips, so the map fills the screen.

### Accessibility

- The current page is marked with `aria-current`.
- Icons are hidden from screen readers, and the link text says what they do.
- Every button has a text label.
- Status messages on the driver page and the map use `role="status"`.
- Focus is shown with a yellow outline, and empty lists explain what to do next.

### How we checked it

- Unit tests cover the page structure (tab bar, highlighted page, chips, account links).
- Each visual change was also checked in **headless Chrome at desktop and phone width**, with real clicks and a fake
  GPS position. This found bugs that the unit tests could not see:
  - on the driver page and the map, a `display` rule overrode `[hidden]`, so both buttons showed;
  - Leaflet's zoom buttons were drawn over the open phone menu;
  - the map covered form fields on phones (issue #15).
