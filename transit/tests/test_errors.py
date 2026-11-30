from django.urls import reverse

from transit.models import Bus, Mark, MarkCategory

from .base import Base


class ErrorPageTests(Base):
    def test_404_uses_site_page(self):
        r = self.client.get(reverse("route_detail", args=[9999]))
        self.assertEqual(r.status_code, 404)
        self.assertContains(r, "This page doesn't exist", status_code=404)
        self.assertContains(r, "BusTracker", status_code=404)  # rendered inside base.html

    def test_404_for_unknown_url(self):
        r = self.client.get("/no-such-page/")
        self.assertContains(r, "Back to the map", status_code=404)

    def test_403_shows_reason_from_view(self):
        self.client.login(username="u2", password="pass12345")
        r = self.client.get(reverse("driver"))
        self.assertContains(r, "You can't open this page", status_code=403, html=False)
        self.assertContains(r, "Only users assigned to a bus can open the driver page.", status_code=403)

    def test_403_without_reason_has_fallback_text(self):
        mark = Mark.objects.create(owner=self.user, category=self.cat, title="Mine", lat=41.43, lng=75.99)
        self.client.login(username="u2", password="pass12345")
        r = self.client.get(reverse("mark_update", args=[mark.pk]))
        self.assertContains(r, "Your account doesn't have access to this page.", status_code=403)


class EmptyStateTests(Base):
    def test_route_search_offers_reset(self):
        r = self.client.get(reverse("route_list"), {"q": "zzz"})
        self.assertContains(r, "No routes match your search.")
        self.assertContains(r, "Show all routes")

    def test_no_buses_offers_new_bus(self):
        Bus.objects.all().delete()
        self.client.login(username="adm", password="pass12345")
        r = self.client.get(reverse("bus_list"))
        self.assertContains(r, "No buses yet.")
        self.assertContains(r, f'href="{reverse("bus_create")}"')

    def test_no_categories_offers_new_category(self):
        MarkCategory.objects.all().delete()
        self.client.login(username="adm", password="pass12345")
        self.assertContains(self.client.get(reverse("category_list")), "+ New category")

    def test_my_marks_empty_links_to_map(self):
        self.client.login(username="u1", password="pass12345")
        r = self.client.get(reverse("my_marks"))
        self.assertContains(r, "You have no marks yet.")
        self.assertContains(r, "Open the map")
