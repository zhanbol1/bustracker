from django.urls import reverse

from transit.models import Mark, MarkCategory
from transit.templatetags.transit_ui import category_style

from .base import Base


class CategoryStyleTests(Base):
    def test_known_names_get_icons_and_colours(self):
        for name, icon_name in [("Park", "tree"), ("Café", "coffee"), ("ATM", "card"), ("Pharmacy", "cross"), ("Shop", "bag")]:
            self.assertEqual(category_style(MarkCategory(name=name)).get("icon"), icon_name, name)

    def test_unknown_name_keeps_its_emoji(self):
        cat = MarkCategory(name="Toilets", icon="🚻")
        self.assertIsNone(category_style(cat)["icon"])


class MarkListDesignTests(Base):
    def setUp(self):
        super().setUp()
        self.park = MarkCategory.objects.create(name="Park", icon="🌳")
        MarkCategory.objects.create(name="Empty", icon="❓")
        Mark.objects.create(owner=self.user, category=self.cat, title="Coffee", lat=41.43, lng=75.99)
        self.m2 = Mark.objects.create(owner=self.other, category=self.park, title="Green", lat=41.44, lng=75.99)

    def test_chips_show_counts_and_skip_empty_categories(self):
        r = self.client.get(reverse("mark_list"))
        self.assertContains(r, "All · 2")
        self.assertContains(r, "Park · 1")
        self.assertNotContains(r, "Empty · 0")

    def test_chip_keeps_search_and_marks_selection(self):
        r = self.client.get(reverse("mark_list"), {"q": "gr", "category": self.park.pk})
        self.assertContains(r, f'href="?q=gr&amp;sort=&amp;category={self.park.pk}"')
        self.assertContains(r, 'class="chip on"')
        self.assertEqual([m.title for m in r.context["marks"]], ["Green"])

    def test_card_links_to_detail_and_map(self):
        r = self.client.get(reverse("mark_list"))
        self.assertContains(r, f'href="{reverse("mark_detail", args=[self.m2.pk])}"')
        self.assertContains(r, f'href="{reverse("map")}?mark={self.m2.pk}"')

    def test_guest_add_button_asks_to_log_in(self):
        self.assertContains(self.client.get(reverse("mark_list")), f'href="{reverse("login")}?next={reverse("map")}"')
