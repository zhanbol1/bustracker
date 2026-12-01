# Abstraction and polymorphism

*Section by Zhanbol (backend lead). Code: `transit/services/`.*

## The problem

BusTracker has to answer one question again and again: **where is this bus right now?** There are two very
different answers:

- In the demo, and while we have no drivers, a bus is **simulated**: it drives back and forth along its route
  line at a constant speed.
- In real use, the bus's position is **the last point its driver's phone sent** to the server, and the bus is
  "offline" if that point is older than two minutes.

The map, the route list, the arrival-time calculator and the API all need positions. If each of them had an
`if mock: … else: …`, every new source (for example, a GPS tracker fitted to the bus) would mean editing all of
them. We used abstraction and polymorphism so that they never need to know where positions come from.

## Abstraction: `LocationProvider`

`transit/services/location.py` defines an **abstract base class**. It says *what* a location source can do, not
*how*:

```python
class LocationProvider(ABC):
    @abstractmethod
    def get_position(self, bus):
        """Return a BusLocation for the bus, or None if there is no position."""

    def is_moving_forward(self, bus):
        """True if the bus moves from the first point of its route line towards the last."""
        return True

    def get_positions(self, buses):
        return [loc for loc in map(self.get_position, buses) if loc is not None]  # simplified
```

- `get_position` is abstract, so `LocationProvider()` cannot be created (a test checks that this raises `TypeError`).
- Every answer has the same shape, the `BusLocation` dataclass: `bus_id`, `plate`, `lat`, `lng`, `online`, `source`.
  Callers only ever see this simple record, never `BusPosition` rows or simulation maths.
- `get_positions` is written once in the base class and works for every subclass, because it only calls
  `get_position`.

Other parts of the code are abstractions in the same spirit:

- `ETACalculator` (`services/eta.py`): `arrivals(stop)` hides "find each bus on the line, measure the distance
  to the stop along the line, allow for the turn-around at the end, divide by the average speed".
- `BusTrackingService.record(bus, lat, lng)` (`services/tracking.py`) hides three business rules: only the
  bus's driver may post, the point must be inside the city, and the speed since the last point must be at most
  120 km/h. The API view just calls `record` and turns its exceptions into HTTP errors.

## Polymorphism: two providers, one call

Two classes implement the abstraction:

| | `MockProvider` | `DriverGPSProvider` |
| --- | --- | --- |
| `get_position` | point on the route line at `(time / cycle + offset) % 1`, always online | the bus's latest `BusPosition`; online if newer than 2 minutes |
| `is_moving_forward` | first half of the cycle = outbound | compares where its last two GPS points lie on the line |

The rest of the program calls the **same methods** and gets the right behaviour for whichever object it holds.
The object is chosen in one place, by configuration (`services/__init__.py`):

```python
PROVIDERS = {"mock": MockProvider, "gps": DriverGPSProvider}

def make_location_provider(source=None):
    source = source or settings.LOCATION_SOURCE   # environment variable, "mock" by default
    return PROVIDERS[source]()

location_provider = make_location_provider()
```

Places that use it polymorphically:

- `api_route_buses`: `location_provider.get_positions(buses)` feeds the bus markers on the map.
- `summarize(route, provider)` (`services/routes.py`): live and offline counts plus the stop diagram on the
  Routes page and in the map panel.
- `ETACalculator(route, provider)`: calls `provider.get_position(bus)` and `provider.is_moving_forward(bus)`
  to know which way each bus is going before measuring the distance to a stop.

None of these functions contains the words "mock" or "GPS". Switching the whole site from simulated to real
buses is one setting, `LOCATION_SOURCE=gps`, with no code changes. Adding a third source would mean writing one
subclass and adding one line to `PROVIDERS`.

## How we know it works

`transit/tests/` checks each provider against the same expectations:

- the abstract class can't be created;
- a mock bus lies on its route and moves over time;
- a GPS bus goes offline after 2 minutes;
- the direction is detected for both providers;
- `make_location_provider` returns the right class for each setting and rejects unknown ones.

Tests for ETAs and route summaries pass a `MockProvider` with a fixed clock, or a small test subclass, to the same
code the site uses. This is polymorphism helping us test, too.
