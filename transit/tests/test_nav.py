from django.urls import reverse

from .base import Base


class NavigationTests(Base):
    def test_phone_tab_bar_is_rendered(self):
        r = self.client.get(reverse("route_list"))
        self.assertContains(r, '<nav class="tabbar" aria-label="Main">')
        self.assertContains(r, f'<a href="{reverse("login")}"')  # guests get a Log in tab

    def test_tab_bar_me_tab_for_users(self):
        self.client.login(username="u1", password="pass12345")
        r = self.client.get(reverse("profile"))
        self.assertContains(r, f'<a href="{reverse("profile")}" class="active"><svg', count=1)

    def test_current_page_is_highlighted(self):
        r = self.client.get(reverse("route_list"))
        self.assertContains(r, f'<a href="{reverse("route_list")}" class="active" aria-current="page">Routes</a>', html=True)
        self.assertContains(r, 'aria-current="page"', count=1)

    def test_detail_page_highlights_its_section(self):
        r = self.client.get(reverse("route_detail", args=[self.route.pk]))
        self.assertContains(r, f'<a href="{reverse("route_list")}" class="active" aria-current="page">Routes</a>', html=True)

    def test_staff_link_highlighted_for_admin(self):
        self.client.login(username="adm", password="pass12345")
        r = self.client.get(reverse("route_create"))
        self.assertContains(r, f'<a href="{reverse("route_create")}" class="active" aria-current="page">+ Route</a>', html=True)

    def test_buses_link_only_for_staff(self):
        self.client.login(username="u1", password="pass12345")
        self.assertNotContains(self.client.get(reverse("map")), f'href="{reverse("bus_list")}"')
        self.client.login(username="adm", password="pass12345")
        r = self.client.get(reverse("bus_list"))
        self.assertContains(r, f'<a href="{reverse("bus_list")}" class="active" aria-current="page">Buses</a>', html=True)

    def test_username_links_to_profile(self):
        self.client.login(username="u1", password="pass12345")
        r = self.client.get(reverse("profile"))
        self.assertContains(r, f'<a href="{reverse("profile")}" class="active" aria-current="page">u1</a>', html=True)
