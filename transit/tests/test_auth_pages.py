from django.contrib.auth.models import User
from django.urls import reverse

from .base import Base


class AuthPagesTests(Base):
    def test_login_page_layout(self):
        r = self.client.get(reverse("login"))
        self.assertContains(r, "Every Naryn bus, on one&nbsp;map.")
        self.assertContains(r, "Welcome back.")
        self.assertNotContains(r, '<header class="topbar">')  # the brand panel replaces the top bar
        self.assertContains(r, '<nav class="tabbar"')         # phones still get the tab bar
        self.assertContains(r, f'href="{reverse("signup")}"')

    def test_login_still_works_and_follows_next(self):
        r = self.client.post(reverse("login"), {"username": "u1", "password": "pass12345", "next": reverse("my_marks")})
        self.assertRedirects(r, reverse("my_marks"))

    def test_wrong_password_shows_error_on_new_page(self):
        r = self.client.post(reverse("login"), {"username": "u1", "password": "nope"})
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Please enter a correct username and password")

    def test_signup_page_and_account_creation(self):
        self.assertContains(self.client.get(reverse("signup")), "Create account")
        r = self.client.post(reverse("signup"), {"username": "newbie", "email": "",
                                                 "password1": "Bus-rider-2026", "password2": "Bus-rider-2026"})
        self.assertRedirects(r, reverse("map"))
        self.assertTrue(User.objects.filter(username="newbie").exists())

    def test_other_pages_keep_the_top_bar(self):
        self.assertContains(self.client.get(reverse("route_list")), '<header class="topbar">')


class SignupDoubleSubmitTests(Base):
    """Two sign-ups with one name at the same moment (a double click) used to crash with IntegrityError."""

    def test_losing_submission_gets_a_form_message_not_a_crash(self):
        from unittest import mock
        from django.db import IntegrityError
        from transit.forms import SignUpForm
        data = {"username": "twice", "email": "", "password1": "Bus-rider-2026", "password2": "Bus-rider-2026"}
        # the other request saved "twice" between this request's check and its save
        with mock.patch.object(SignUpForm, "save", side_effect=IntegrityError("UNIQUE constraint failed: auth_user.username")):
            r = self.client.post(reverse("signup"), data)
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "This username was just taken.")
        self.assertContains(r, f'href="{reverse("login")}"')
        self.assertFalse(r.wsgi_request.user.is_authenticated)

    def test_forms_cannot_be_sent_twice(self):
        page = self.client.get(reverse("signup")).content.decode()
        self.assertIn("form.dataset.sent", page)
        self.assertIn("btn.disabled = true", page)
