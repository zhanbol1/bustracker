# Inheritance, and our models and their relationships

*Section by Aitunuk (database lead). Code: `transit/models.py`, `transit/migrations/`, `transit/fixtures/`.
The full ER diagram is in [`docs/models.md`](../models.md) and [`docs/er-diagram.drawio`](../er-diagram.drawio).*

## Inheritance

Inheritance lets a class reuse and extend another class's fields and behaviour. We use it in two ways: our own
base classes, and Django's classes that we extend.

### Our base classes

**`TimeStampedModel`: an abstract model.** Four of our models need to know when a row was created and last
changed. Instead of repeating two fields four times, they inherit them:

```python
class TimeStampedModel(models.Model):
    """Abstract base model (inheritance): shared timestamp fields for all models."""
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True

class Route(TimeStampedModel): ...
class Stop(TimeStampedModel): ...
class Bus(TimeStampedModel): ...
class Mark(TimeStampedModel): ...
```

`abstract = True` means `TimeStampedModel` has **no table of its own**: Django copies its fields into each child
table (`transit_route.created_at`, …). We use `created_at` for real features:
- the daily limit of 10 marks counts marks created in the last 24 hours;
- the marks page sorts by newest first, and each mark card shows its date.

**`LocationProvider` → `MockProvider`, `DriverGPSProvider`.** The children inherit `get_positions()` and the
default `is_moving_forward()`, implement the abstract `get_position()`, and override `is_moving_forward()`
where they can do better. Zhanbol's section explains how this gives polymorphism. Our tests also inherit from
`MockProvider` to make a provider that puts a bus exactly where a test needs it.

### Extending Django's classes

Most of our classes are subclasses of Django classes. We inherit what Django already does well and add only our
part:

| Our class | Inherits from | What we add |
| --- | --- | --- |
| `Route`, `Stop`, `Bus`, `Mark`, … | `models.Model` (through `TimeStampedModel`) | fields, `clean()` validation (route at least 2 points, inside the city), `can_edit()` |
| `MarkForm`, `RouteForm`, `BusForm`, `MarkCategoryForm` | `forms.ModelForm` | which fields to show; `RouteForm` turns the map editor's JSON into a line and stops; `BusForm` only offers drivers who are free |
| `SignUpForm` | `UserCreationForm` | an optional email field; password checks are inherited |
| `load_demo.Command` | `BaseCommand` | loads the Naryn fixture, buses and demo users |
| test classes | our `Base`, which inherits `TestCase` | every test file reuses the same users, route and bus from `Base.setUp` |

## Our models and their relationships

| Model | What it stores |
| --- | --- |
| `Route` | number, name, colour, the line as `[[lat, lng], …]`, active flag |
| `Stop` | a named point; shared by routes |
| `RouteStop` | which stops a route has, **in which order** |
| `Bus` | plate, route, optional **driver**, in-service flag |
| `BusPosition` | GPS points sent by a driver's phone, with time |
| `MarkCategory` / `Mark` | places users pin on the map (café, pharmacy, …) |
| `User` | Django's built-in user: guests, users, drivers, admins |

### Relationships and why we chose them

- **Route ↔ Stop, many-to-many through `RouteStop`.** One stop (for example "Center") serves several routes, and
  each route visits its stops in its own order. A plain `ManyToManyField` can't store the order, so `RouteStop`
  has an `order` column. `UNIQUE (route, order)` stops two stops from taking the same place.
- **Route → Bus, one-to-many.** A bus serves one route; deleting a route deletes its buses (`CASCADE`).
- **User → Bus, one-to-one (`Bus.driver`), optional.** One driver drives one bus, and the unique column makes the
  **database** enforce it, not just the form. `on_delete=SET_NULL`: deleting a driver's account keeps the bus.
  `user.bus` gives a driver's bus, which the driver page and the position API use for their access checks.
- **Bus → BusPosition, one-to-many.** The GPS history. An index on `(bus, recorded_at)` makes "latest position
  of each bus" fast, which the map asks every 3 seconds.
- **MarkCategory → Mark, one-to-many with `PROTECT`.** A category that still has marks can't be deleted; the
  category page explains this instead of showing an error.
- **User → Mark, one-to-many.** Marks belong to their author, and only the author or an admin may change them
  (`Mark.can_edit`).

### Constraints added in migration `0002`

`Bus.driver` (one-to-one), `UNIQUE (Stop.name, lat, lng)` so the same stop is never stored twice, and the
`(bus, recorded_at)` index. Tests check each constraint by trying to break it (for example, giving one driver two
buses must raise `IntegrityError`).

### Real data

`transit/fixtures/naryn.json` holds our real Naryn routes, traced over the streets in the route editor and
exported with `dumpdata`: route 1 (12.7 km) and route 2 (15.7 km). `load_demo` loads them by route number and
adds demo buses, users and a driver. A fresh clone works after `migrate` and `load_demo`. Stop names are still to
be added by the team; the loader already reads stops from the fixture when they are there.
