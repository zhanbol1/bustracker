from datetime import timedelta

from django.urls import reverse
from django.utils import timezone

from transit.models import Bus, BusPosition, Route
from transit.services.location import DriverGPSProvider, MockProvider
from transit.services.routes import RouteService, _diagram_position, summarize

from .base import Base

LINE = [[41.4300, 75.9700], [41.4300, 75.9900]]
STOPS = [{"name": n, "lat": 41.43, "lng": lng} for n, lng in [("West", 75.97), ("Mid", 75.975), ("East", 75.99)]]


class DiagramPositionTests(Base):
    def test_stops_are_evenly_spaced_even_if_distances_are_not(self):
        # stops at 0 m, 100 m and 1000 m: a bus at 100 m sits exactly on the middle stop
        self.assertEqual(_diagram_position(100, [0, 100, 1000]), .5)

    def test_bus_between_stops_is_interpolated(self):
        self.assertAlmostEqual(_diagram_position(550, [0, 100, 1000]), .75)

    def test_bus_before_first_or_after_last_stop_is_clamped(self):
        self.assertEqual(_diagram_position(-5, [10, 20]), 0)
        self.assertEqual(_diagram_position(99, [10, 20]), 1)


class SummarizeTests(Base):
    def setUp(self):
        super().setUp()
        self.line_route = Route.objects.create(number="7", name="Line", path=LINE)
        RouteService.save(self.line_route, STOPS)

    def test_counts_and_subtitle(self):
        Bus.objects.create(route=self.line_route, plate="L1")
        Bus.objects.create(route=self.line_route, plate="L2", is_active=False)
        s = summarize(self.line_route, MockProvider(clock=lambda: 0))
        self.assertEqual((s.live, s.offline, s.stop_count), (1, 0, 3))
        self.assertEqual(s.subtitle, "West → East")
        self.assertEqual(s.stop_marks, [0, 50, 100])
        self.assertEqual(len(s.bus_marks), 1)

    def test_gps_bus_offline_is_counted_but_not_drawn(self):
        bus = Bus.objects.create(route=self.line_route, plate="G1")
        p = BusPosition.objects.create(bus=bus, lat=41.43, lng=75.98)
        BusPosition.objects.filter(pk=p.pk).update(recorded_at=timezone.now() - timedelta(minutes=10))
        s = summarize(self.line_route, DriverGPSProvider())
        self.assertEqual((s.live, s.offline, s.bus_marks), (0, 1, []))

    def test_live_gps_bus_is_placed_between_its_stops(self):
        bus = Bus.objects.create(route=self.line_route, plate="G2")
        BusPosition.objects.create(bus=bus, lat=41.43, lng=75.9825)  # halfway between Mid and East
        s = summarize(self.line_route, DriverGPSProvider())
        self.assertAlmostEqual(s.bus_marks[0], 75, delta=1)


class RouteListPageTests(Base):
    def test_api_includes_counts(self):
        data = self.client.get(reverse("api_routes")).json()["routes"][0]
        self.assertEqual((data["buses_live"], data["buses_offline"]), (1, 0))
        self.assertIn("stops", data)

    def test_page_shows_status_and_stop_count(self):
        RouteService.save(self.route, STOPS)
        r = self.client.get(reverse("route_list"))
        self.assertContains(r, "1 bus live")
        self.assertContains(r, "3 stops")
        self.assertContains(r, "West → East")
        self.assertContains(r, 'class="ld-bus"', count=1)

    def test_route_without_buses(self):
        Bus.objects.all().delete()
        self.assertContains(self.client.get(reverse("route_list")), "No buses now")
