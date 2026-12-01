"""Fills the database with demo data: python manage.py load_demo

Routes come from transit/fixtures/naryn.json: real Naryn routes traced in the route editor and
exported with `python manage.py dumpdata transit.route transit.stop transit.routestop --indent 2`.
Buses, users and marks are demo data.
"""
import json
from pathlib import Path

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.db import transaction

from transit.models import Bus, Mark, MarkCategory, Route
from transit.services.routes import RouteService

FIXTURE = Path(__file__).resolve().parents[2] / "fixtures" / "naryn.json"
BUSES_PER_ROUTE = 2


def read_fixture(path=FIXTURE):
    """Routes from a dumpdata file, each with its ordered stops (if the file has any)."""
    objects = json.loads(Path(path).read_text(encoding="utf-8"))
    by_model = {}
    for obj in objects:
        by_model.setdefault(obj["model"], {})[obj["pk"]] = obj["fields"]
    stops = by_model.get("transit.stop", {})
    route_stops = sorted(by_model.get("transit.routestop", {}).values(), key=lambda rs: rs["order"])
    routes = []
    for pk, fields in by_model.get("transit.route", {}).items():
        ordered = [stops[rs["stop"]] for rs in route_stops if rs["route"] == pk]
        routes.append({**fields, "stops": [{"name": st["name"], "lat": st["lat"], "lng": st["lng"]} for st in ordered]})
    return sorted(routes, key=lambda r: r["number"])


CATEGORIES = [("Cafe", "☕"), ("Pharmacy", "💊"), ("ATM", "🏧"), ("Shop", "🛒"), ("Park", "🌳")]

MARKS = [
    ("Cafe", "Cozy coffee shop", "Good coffee and power outlets by the window.", 41.4308, 75.9930),
    ("Park", "City park", "Shady in summer, a nice place to wait for the bus.", 41.4315, 75.9975),
    ("Pharmacy", "Pharmacy by the stop", "", 41.4292, 76.0105),
    ("ATM", "ATM in the center", "", 41.4298, 75.9960),
]


class Command(BaseCommand):
    help = "Load demo data (routes, buses, users, marks)"

    @transaction.atomic
    def handle(self, *args, **options):
        admin, created = User.objects.get_or_create(username="admin", defaults={"is_staff": True, "is_superuser": True})
        if created:
            admin.set_password("admin12345"); admin.save()
        user, created = User.objects.get_or_create(username="aibek")
        if created:
            user.set_password("demo12345"); user.save()

        driver, created = User.objects.get_or_create(username="driver")
        if created:
            driver.set_password("demo12345"); driver.save()

        routes = read_fixture()
        for data in routes:
            route, _ = Route.objects.update_or_create(
                number=data["number"],
                defaults={"name": data["name"], "color": data["color"], "path": data["path"], "is_active": data["is_active"]})
            RouteService.save(route, data["stops"])
            for i in range(BUSES_PER_ROUTE):
                Bus.objects.update_or_create(
                    plate=f"06 KG {data['number']}0{i + 1} NRN",
                    defaults={"route": route, "mock_offset": i / BUSES_PER_ROUTE})

        # the driver page needs a user assigned to a bus
        first_bus = Bus.objects.filter(route__number=routes[0]["number"]).order_by("plate").first() if routes else None
        if first_bus and not Bus.objects.filter(driver=driver).exists():
            first_bus.driver = driver
            first_bus.save()

        cats = {name: MarkCategory.objects.get_or_create(name=name, defaults={"icon": icon})[0]
                for name, icon in CATEGORIES}
        for cat, title, desc, lat, lng in MARKS:
            Mark.objects.get_or_create(owner=user, title=title,
                                       defaults={"category": cats[cat], "description": desc, "lat": lat, "lng": lng})

        self.stdout.write(self.style.SUCCESS(
            "Done. Admin: admin / admin12345 · User: aibek / demo12345 · Driver: driver / demo12345"))
