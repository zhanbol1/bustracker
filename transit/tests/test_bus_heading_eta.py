from django.urls import reverse

from transit.models import Bus, Route
from transit.services.eta import ETACalculator
from transit.services.geo import Polyline
from transit.services.location import MockProvider
from transit.services.routes import RouteService

from .base import Base
from .test_eta import FixedProvider

LINE = [[41.4300, 75.9700], [41.4300, 75.9900]]   # straight west -> east
BEND = [[41.4300, 75.9700], [41.4300, 75.9800], [41.4400, 75.9800]]  # east, then north


class BearingTests(Base):
    def test_direction_of_travel(self):
        line = Polyline(LINE)
        self.assertEqual(round(line.bearing_at(100)), 90)            # driving east
        self.assertEqual(round(line.bearing_at(100, forward=False)), 270)  # driving back west

    def test_follows_the_segment_the_bus_is_on(self):
        line = Polyline(BEND)
        first = line._segments[0]
        self.assertEqual(round(line.bearing_at(first / 2)), 90)
        self.assertEqual(round(line.bearing_at(first + 10)), 0)    # after the bend: north

    def test_skips_zero_length_segments(self):
        line = Polyline([[41.43, 75.97], [41.43, 75.97], [41.44, 75.97]])
        self.assertEqual(round(line.bearing_at(0)), 0)


class ArrivalsAtTests(Base):
    def setUp(self):
        super().setUp()
        self.line_route = Route.objects.create(number="9", name="Line", path=LINE)
        RouteService.save(self.line_route, [{"name": "East", "lat": 41.43, "lng": 75.99}])
        Bus.objects.create(route=self.line_route, plate="+996000000000")

    def test_same_as_stop_arrivals_at_the_stop(self):
        calc = ETACalculator(self.line_route, FixedProvider((41.43, 75.98)))
        stop = self.line_route.ordered_stops()[0]
        self.assertEqual(calc.arrivals_at(stop.lat, stop.lng), calc.arrivals(stop))

    def test_point_beside_the_route_uses_the_nearest_point_on_it(self):
        calc = ETACalculator(self.line_route, FixedProvider((41.43, 75.98)))
        beside = calc.arrivals_at(41.4310, 75.9850)[0]   # ~110 m north of the line
        on_line = calc.arrivals_at(41.4300, 75.9850)[0]
        self.assertAlmostEqual(beside.distance_m, on_line.distance_m, delta=2)


class BusApiHeadingEtaTests(Base):
    def url(self):
        return reverse("api_route_buses", args=[self.route.pk])

    def test_every_bus_has_a_heading(self):
        bus = self.client.get(self.url()).json()["buses"][0]
        self.assertIn(bus["heading"], range(0, 360))

    def test_location_adds_arrival_time_and_walk_distance(self):
        data = self.client.get(self.url(), {"lat": 41.4310, "lng": 75.9800}).json()
        self.assertIn("eta_s", data["buses"][0])
        self.assertIn("eta_min", data["buses"][0])
        self.assertAlmostEqual(data["you"]["walk_m"], 111, delta=5)

    def test_without_or_with_bad_location_no_eta(self):
        for params in [{}, {"lat": "x", "lng": "75.98"}, {"lat": "41.43"}]:
            data = self.client.get(self.url(), params).json()
            self.assertIsNone(data["you"])
            self.assertNotIn("eta_s", data["buses"][0])

    def test_mock_bus_heading_matches_its_direction(self):
        self.bus.mock_offset = .1   # outbound on a west -> east line
        self.bus.save()
        provider = MockProvider(clock=lambda: 0)
        self.assertTrue(provider.is_moving_forward(self.bus))
        self.assertEqual(round(Polyline(self.route.path).bearing_at(10)), 90)
