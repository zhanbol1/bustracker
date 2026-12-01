from datetime import timedelta

from django.urls import reverse
from django.utils import timezone

from transit.models import BusPosition, Mark
from transit.services.marks import MarkService

from .base import Base


class ProfileTests(Base):
    def get(self, username):
        self.client.login(username=username, password="pass12345")
        return self.client.get(reverse("profile"))

    def test_guest_is_sent_to_login(self):
        r = self.client.get(reverse("profile"))
        self.assertRedirects(r, reverse("login") + "?next=" + reverse("profile"))

    def test_shows_username_and_mark_count(self):
        Mark.objects.create(owner=self.user, category=self.cat, title="A", lat=41.43, lng=75.99)
        Mark.objects.create(owner=self.user, category=self.cat, title="B", lat=41.44, lng=75.99)
        Mark.objects.create(owner=self.other, category=self.cat, title="C", lat=41.43, lng=75.98)
        r = self.get("u1")
        self.assertContains(r, "<h1>u1</h1>", html=True)
        self.assertContains(r, "2 marks")
        self.assertContains(r, f"{MarkService.DAILY_LIMIT - 2} of {MarkService.DAILY_LIMIT} left today")

    def test_user_without_bus_has_no_bus_card(self):
        r = self.get("u1")
        self.assertIsNone(r.context["bus"])
        self.assertNotContains(r, "Your bus")
        self.assertContains(r, "User ·")

    def test_driver_sees_bus_and_last_position(self):
        self.bus.driver = self.user
        self.bus.save()
        p = BusPosition.objects.create(bus=self.bus, lat=41.43, lng=75.99)
        BusPosition.objects.filter(pk=p.pk).update(recorded_at=timezone.now() - timedelta(minutes=3))
        r = self.get("u1")
        self.assertContains(r, "Your bus: TEST1")
        self.assertContains(r, "Last position sent 3")
        self.assertContains(r, f'href="{reverse("driver")}"')
        self.assertContains(r, "Driver ·")

    def test_driver_without_positions(self):
        self.bus.driver = self.user
        self.bus.save()
        self.assertContains(self.get("u1"), "No position sent yet")

    def test_admin_role(self):
        self.assertContains(self.get("adm"), "Admin ·")


class MarksLeftTodayTests(Base):
    def test_counts_only_last_24_hours(self):
        old = Mark.objects.create(owner=self.user, category=self.cat, title="Old", lat=41.43, lng=75.99)
        Mark.objects.filter(pk=old.pk).update(created_at=timezone.now() - timedelta(days=2))
        Mark.objects.create(owner=self.user, category=self.cat, title="New", lat=41.44, lng=75.99)
        self.assertEqual(MarkService(self.user).marks_left_today(), MarkService.DAILY_LIMIT - 1)


class AccountLinksTests(Base):
    """On phones the tab bar has four tabs; the profile lists the rest of the menu."""

    def links(self, username):
        self.client.login(username=username, password="pass12345")
        return self.client.get(reverse("profile"))

    def test_user_sees_my_marks_and_logout_only(self):
        r = self.links("u1")
        self.assertContains(r, f'href="{reverse("my_marks")}"')
        self.assertContains(r, f'action="{reverse("logout")}"')
        self.assertNotContains(r, f'href="{reverse("category_list")}"')

    def test_staff_see_admin_pages(self):
        r = self.links("adm")
        for name in ["bus_list", "category_list", "route_create"]:
            self.assertContains(r, f'href="{reverse(name)}"')
