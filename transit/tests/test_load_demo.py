import json
import tempfile
from io import StringIO
from pathlib import Path

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase

from transit.management.commands.load_demo import FIXTURE, read_fixture
from transit.models import Bus, Route


class NarynFixtureTests(TestCase):
    def test_fixture_routes_are_valid(self):
        routes = read_fixture()
        self.assertEqual([r["number"] for r in routes], ["1", "2"])
        for r in routes:
            Route(number=r["number"], name=r["name"], path=r["path"]).full_clean()  # >= 2 points, inside the city

    def test_reads_stops_in_order_when_the_fixture_has_them(self):
        data = [
            {"model": "transit.route", "pk": 5, "fields": {"number": "9", "name": "x", "color": "#000000", "is_active": True,
                                                           "path": [[41.43, 75.97], [41.43, 75.99]]}},
            {"model": "transit.stop", "pk": 1, "fields": {"name": "B", "lat": 41.43, "lng": 75.99}},
            {"model": "transit.stop", "pk": 2, "fields": {"name": "A", "lat": 41.43, "lng": 75.97}},
            {"model": "transit.routestop", "pk": 1, "fields": {"route": 5, "stop": 1, "order": 2}},
            {"model": "transit.routestop", "pk": 2, "fields": {"route": 5, "stop": 2, "order": 1}},
        ]
        with tempfile.TemporaryDirectory() as d:
            path = Path(d, "f.json")
            path.write_text(json.dumps(data), encoding="utf-8")
            self.assertEqual([s["name"] for s in read_fixture(path)[0]["stops"]], ["A", "B"])


class LoadDemoTests(TestCase):
    def load(self):
        call_command("load_demo", stdout=StringIO())

    def test_loads_real_routes_with_buses_and_a_driver(self):
        self.load()
        fixture = {r["number"]: r for r in read_fixture()}
        for number, data in fixture.items():
            self.assertEqual(Route.objects.get(number=number).path, data["path"])
        self.assertEqual(Bus.objects.count(), 2 * len(fixture))
        self.assertEqual(User.objects.get(username="driver").bus.route.number, "1")

    def test_running_twice_changes_nothing(self):
        self.load()
        counts = (Route.objects.count(), Bus.objects.count(), User.objects.count())
        self.load()
        self.assertEqual((Route.objects.count(), Bus.objects.count(), User.objects.count()), counts)

    def test_fixture_file_is_in_the_repo(self):
        self.assertTrue(FIXTURE.exists())
