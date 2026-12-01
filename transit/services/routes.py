from dataclasses import dataclass, field

from django.db import transaction

from ..models import RouteStop, Stop
from .geo import Polyline


class RouteService:
    """Saves a route together with its ordered list of stops."""

    @staticmethod
    @transaction.atomic
    def save(route, stops):
        route.full_clean()  # validates the line: >= 2 points, all inside the city
        route.save()
        route.route_stops.all().delete()
        for order, s in enumerate(stops, start=1):
            stop, _ = Stop.objects.get_or_create(name=s["name"], lat=s["lat"], lng=s["lng"])
            RouteStop.objects.create(route=route, stop=stop, order=order)
        return route


@dataclass
class RouteSummary:
    """What the route list and the map panel show for one route."""

    route: object
    stop_names: list
    live: int
    offline: int
    stop_marks: list = field(default_factory=list)  # % along the stop diagram, one per stop
    bus_marks: list = field(default_factory=list)   # % along the stop diagram, one per live bus

    @property
    def stop_count(self):
        return len(self.stop_names)

    @property
    def subtitle(self):
        return f"{self.stop_names[0]} → {self.stop_names[-1]}" if self.stop_count > 1 else ""


def _diagram_position(along, stop_alongs):
    """Place a bus on a diagram where stops are evenly spaced (like a metro map)."""
    points = sorted((a, i / (len(stop_alongs) - 1)) for i, a in enumerate(stop_alongs))
    if along <= points[0][0]:
        return points[0][1]
    for (a1, f1), (a2, f2) in zip(points, points[1:]):
        if along <= a2:
            return f1 if a2 == a1 else f1 + (f2 - f1) * (along - a1) / (a2 - a1)
    return points[-1][1]


def summarize(route, provider):
    stops = route.ordered_stops()
    positions = provider.get_positions(route.buses.filter(is_active=True).select_related("route"))
    live = [p for p in positions if p.online]
    summary = RouteSummary(route, [s.name for s in stops], live=len(live), offline=len(positions) - len(live))
    if len(stops) > 1:
        summary.stop_marks = [100 * i / (len(stops) - 1) for i in range(len(stops))]
        if len(route.path) > 1:
            line = Polyline(route.path)
            stop_alongs = [line.locate(s.lat, s.lng) for s in stops]
            summary.bus_marks = [100 * _diagram_position(line.locate(p.lat, p.lng), stop_alongs) for p in live]
    return summary
