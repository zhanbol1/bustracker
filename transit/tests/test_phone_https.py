"""Phones need HTTPS for location; the site runs behind an HTTPS tunnel (README: Open on a phone)."""
from django.test import Client, override_settings
from django.urls import reverse

from .base import Base

HOST = "abc-demo.trycloudflare.com"
TUNNEL = {"HTTP_HOST": HOST, "HTTP_X_FORWARDED_PROTO": "https"}  # what the tunnel sends to runserver


@override_settings(ALLOWED_HOSTS=[".trycloudflare.com"])
class TunnelLoginTests(Base):
    def log_in_through_tunnel(self):
        client = Client(enforce_csrf_checks=True)
        client.get(reverse("login"), **TUNNEL)
        token = client.cookies["csrftoken"].value
        return client.post(reverse("login"), {"username": "u1", "password": "pass12345", "csrfmiddlewaretoken": token},
                           HTTP_ORIGIN=f"https://{HOST}", HTTP_REFERER=f"https://{HOST}/accounts/login/", **TUNNEL)

    @override_settings(SECURE_PROXY_SSL_HEADER=("HTTP_X_FORWARDED_PROTO", "https"))
    def test_login_works_when_the_tunnel_header_is_trusted(self):
        r = self.log_in_through_tunnel()
        self.assertEqual(r.status_code, 302)
        self.assertEqual(r.wsgi_request.user.username, "u1")
        self.assertTrue(r.wsgi_request.is_secure())

    @override_settings(SECURE_PROXY_SSL_HEADER=None)
    def test_without_it_the_login_is_rejected(self):
        # the bug this setting fixes: the https:// page's Origin doesn't match what Django sees (http://)
        self.assertEqual(self.log_in_through_tunnel().status_code, 403)


class PhoneMessageTests(Base):
    def test_map_explains_how_to_get_location_on_a_phone(self):
        self.assertContains(self.client.get(reverse("map")), "Open BusTracker through its https link")
