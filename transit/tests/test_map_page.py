from django.urls import reverse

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
