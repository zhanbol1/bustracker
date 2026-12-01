import json

from django.urls import reverse

from transit.services.routes import RouteService

from .base import PATH, Base


class RouteEditorTests(Base):
    def setUp(self):
        super().setUp()
        RouteService.save(self.route, [
            {"name": "A", "lat": 41.43, "lng": 75.970},
            {"name": "B", "lat": 41.43, "lng": 75.980},
            {"name": "C", "lat": 41.43, "lng": 75.990},
        ])
        self.client.login(username="adm", password="pass12345")

    def save(self, path, stops):
        return self.client.post(reverse("route_update", args=[self.route.pk]), {
            "number": self.route.number, "name": self.route.name, "color": "#2563eb", "is_active": "on",
            "path": json.dumps(path), "stops": json.dumps(stops)})

    def test_editor_has_draggable_points_and_order_buttons(self):
        r = self.client.get(reverse("route_update", args=[self.route.pk]))
        self.assertContains(r, "draggable: true", count=2)
        self.assertContains(r, "data-move")

    def test_reordered_stops_are_saved_in_new_order(self):
        stops = [{"name": n, "lat": 41.43, "lng": lng} for n, lng in [("B", 75.98), ("A", 75.97), ("C", 75.99)]]
        self.assertEqual(self.save(PATH, stops).status_code, 302)
        self.assertEqual([s.name for s in self.route.ordered_stops()], ["B", "A", "C"])

    def test_moved_stop_and_point_are_saved(self):
        moved_path = [[41.4310, 75.9700], [41.4300, 75.9900]]
        stops = [{"name": "A", "lat": 41.4312, "lng": 75.9705}]
        self.save(moved_path, stops)
        self.route.refresh_from_db()
        self.assertEqual(self.route.path, moved_path)
        stop = self.route.ordered_stops()[0]
        self.assertEqual((stop.lat, stop.lng), (41.4312, 75.9705))

    def test_point_dragged_outside_city_is_rejected(self):
        r = self.save([[40.0, 70.0], [41.43, 75.99]], [])
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.context["form"].errors)
        self.route.refresh_from_db()
        self.assertEqual(self.route.path, PATH)

    def test_editor_has_selection_tools(self):
        r = self.client.get(reverse("route_update", args=[self.route.pk]))
        for element_id in ["selectionBar", "selectBetween", "deleteSelected", "deselect", "reverse", "undo"]:
            self.assertContains(r, f'id="{element_id}"')

    def test_line_after_deleting_points_still_needs_two(self):
        # deleting almost every point in the editor must still be caught by the server
        r = self.save([[41.43, 75.97]], [])
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.context["form"].errors)
