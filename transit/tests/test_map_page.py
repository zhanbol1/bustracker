import re
from pathlib import Path

from django.conf import settings
from django.test import TestCase
from django.urls import reverse

from transit.models import Mark

from .base import Base


class MapPageTests(Base):
    def setUp(self):
        super().setUp()
        self.page = self.client.get(reverse("map"))

    def test_stop_popup_uses_eta_api(self):
        # the JS builds /api/routes/<id>/stops/<stop_id>/eta/; keep it in sync with urls.py
        self.assertEqual(reverse("api_stop_eta", args=[1, 2]), "/api/routes/1/stops/2/eta/")
        self.assertContains(self.page, "/stops/${stop.id}/eta/")

    def test_stops_do_not_trigger_add_mark_popup(self):
        self.assertContains(self.page, "bubblingMouseEvents: false")

    def test_locate_and_follow_elements_present(self):
        self.assertContains(self.page, 'id="mapToast"')
        self.assertContains(self.page, 'id="followBar"')
        self.assertContains(self.page, "LocateControl")


class PhoneLayoutTests(TestCase):
    """Issue #15: on phones the full-screen map rule covered forms on every page with a map."""

    def test_full_screen_map_rule_only_targets_home_map(self):
        css = Path(settings.BASE_DIR, "transit/static/transit/style.css").read_text(encoding="utf-8")
        unscoped = re.findall(r"(?m)^\s*#map\s*\{[^}]*position:\s*absolute", css)
        self.assertEqual(unscoped, [], "use .map-layout #map so editor and form maps stay in the page flow")
        self.assertRegex(css, r"\.map-layout #map\s*\{[^}]*position:\s*absolute")


class MapDesignTests(Base):
    def test_panel_parts_and_ui_data(self):
        Mark.objects.create(owner=self.user, category=self.cat, title="Coffee", lat=41.43, lng=75.99)
        r = self.client.get(reverse("map"))
        self.assertContains(r, 'id="routeSummary"')
        self.assertContains(r, 'id="mapUi"')                          # icons and category colours for the script
        self.assertContains(r, f'data-category="{self.cat.pk}"')     # a chip for each category that has marks
        self.assertIn("Cafe", r.context["map_ui"]["categories"])

    def test_empty_categories_have_no_chip(self):
        self.assertNotContains(self.client.get(reverse("map")), f'data-category="{self.cat.pk}"')

    def test_guest_sees_log_in_card_and_user_does_not(self):
        self.assertContains(self.client.get(reverse("map")), "Log in to pin it for everyone.")
        self.client.login(username="u1", password="pass12345")
        self.assertContains(self.client.get(reverse("map")), "Click the map to pin it for everyone.")

    def test_links_from_other_pages_are_handled(self):
        r = self.client.get(reverse("map"))
        self.assertContains(r, "params.get('route')")
        self.assertContains(r, "params.get('mark')")


class RouteLineStyleTests(Base):
    """Overlapping routes should stay visible: lines are see-through and blend."""

    def test_map_and_detail_use_see_through_lines(self):
        for url in [reverse("map"), reverse("route_detail", args=[self.route.pk])]:
            r = self.client.get(url)
            self.assertContains(r, "opacity: .55")
            self.assertContains(r, "className: 'route-line'")

    def test_route_lines_blend(self):
        css = Path(settings.BASE_DIR, "transit/static/transit/style.css").read_text(encoding="utf-8")
        self.assertRegex(css, r"\.route-line\s*\{\s*mix-blend-mode:\s*multiply")


class BusMarkerTests(Base):
    """Bus markers: circle with a heading arrow; arrival time to the user; the plate (a phone number) is never shown."""

    def setUp(self):
        super().setUp()
        self.page = self.client.get(reverse("map")).content.decode()

    def test_markers_have_arrow_and_eta_badge(self):
        for part in ['class="bus-arrow"', 'class="bus-circle"', 'class="bus-eta"', "rotate(${b.heading}deg)"]:
            self.assertIn(part, self.page)

    def test_map_sends_the_user_location_for_arrival_times(self):
        self.assertIn("?lat=${myLocation.lat.toFixed(6)}&lng=${myLocation.lng.toFixed(6)}", self.page)

    def test_plate_is_not_shown_on_the_map(self):
        self.assertNotIn(".plate", self.page)
