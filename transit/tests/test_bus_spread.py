"""Buses on one route get different mock offsets, so they are never drawn on top of each other."""
import importlib

from django.apps import apps
from django.urls import reverse

from transit.models import Bus, free_offset
from transit.services.location import MockProvider

from .base import Base

spread_migration = importlib.import_module("transit.migrations.0003_spread_stacked_buses")


class FreeOffsetTests(Base):
    def test_picks_the_middle_of_the_biggest_gap(self):
        self.assertEqual(free_offset([]), 0.0)
        self.assertEqual(free_offset([0]), 0.5)
        self.assertEqual(free_offset([0, .5, .75]), .25)
        self.assertEqual(free_offset([.9]), .4)   # gaps wrap around at 1


class BusSpreadTests(Base):
    def test_second_bus_on_a_route_is_not_stacked(self):
        second = Bus.objects.create(route=self.route, plate="TEST2")
        self.assertNotEqual(second.mock_offset, self.bus.mock_offset)
        provider = MockProvider(clock=lambda: 100)
        a, b = provider.get_position(self.bus), provider.get_position(second)
        self.assertNotEqual((a.lat, a.lng), (b.lat, b.lng))

    def test_bus_created_on_the_buses_page_is_spread(self):
        self.client.login(username="adm", password="pass12345")
        self.client.post(reverse("bus_create"), {"plate": "NEW1", "route": self.route.pk, "driver": "", "is_active": "on"})
        self.assertEqual(Bus.objects.get(plate="NEW1").mock_offset, 0.5)

    def test_chosen_offsets_are_kept_and_editing_does_not_move_a_bus(self):
        other = Bus.objects.create(route=self.route, plate="TEST2", mock_offset=.3)
        other.plate = "TEST2-B"
        other.save()
        self.assertEqual(Bus.objects.get(pk=other.pk).mock_offset, .3)

    def test_buses_on_different_routes_may_share_an_offset(self):
        from transit.models import Route
        route2 = Route.objects.create(number="2", name="Two", path=self.route.path)
        self.assertEqual(Bus.objects.create(route=route2, plate="R2").mock_offset, 0.0)


class SpreadMigrationTests(Base):
    def test_stacked_buses_are_spread_and_others_left_alone(self):
        b2 = Bus.objects.create(route=self.route, plate="TEST2")
        b3 = Bus.objects.create(route=self.route, plate="TEST3")
        Bus.objects.filter(pk__in=[self.bus.pk, b2.pk, b3.pk]).update(mock_offset=0)  # stacked, like old data
        spread_migration.spread_stacked_buses(apps, None)
        offsets = sorted(Bus.objects.filter(route=self.route).values_list("mock_offset", flat=True))
        self.assertEqual(offsets, [0.0, 0.3333, 0.6667])
