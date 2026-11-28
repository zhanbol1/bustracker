from django.urls import reverse

from transit.models import Mark, MarkCategory

from .base import Base


class CategoryAccessTests(Base):
    def test_guest_is_sent_to_login(self):
        r = self.client.get(reverse("category_list"))
        self.assertRedirects(r, reverse("login") + "?next=" + reverse("category_list"))

    def test_regular_user_cannot_open_or_delete(self):
        self.client.login(username="u1", password="pass12345")
        for url in [reverse("category_list"), reverse("category_create"),
                    reverse("category_update", args=[self.cat.pk])]:
            self.assertEqual(self.client.get(url).status_code, 302, url)
        self.client.post(reverse("category_delete", args=[self.cat.pk]))
        self.assertTrue(MarkCategory.objects.filter(pk=self.cat.pk).exists())


class CategoryAdminBase(Base):
    def setUp(self):
        super().setUp()
        self.client.login(username="adm", password="pass12345")

    def add_mark(self):
        return Mark.objects.create(owner=self.user, category=self.cat, title="Coffee", lat=41.43, lng=75.99)


class CategoryListAndFormTests(CategoryAdminBase):
    def test_list_shows_mark_count(self):
        self.add_mark()
        r = self.client.get(reverse("category_list"))
        self.assertContains(r, "Cafe")
        self.assertContains(r, "1 mark<")

    def test_create(self):
        r = self.client.post(reverse("category_create"), {"name": "Bakery", "icon": "🥐"})
        self.assertRedirects(r, reverse("category_list"))
        self.assertEqual(MarkCategory.objects.get(name="Bakery").icon, "🥐")

    def test_edit(self):
        self.client.post(reverse("category_update", args=[self.cat.pk]), {"name": "Coffee", "icon": "☕"})
        self.cat.refresh_from_db()
        self.assertEqual(self.cat.name, "Coffee")

    def test_duplicate_name_shows_error(self):
        r = self.client.post(reverse("category_create"), {"name": "Cafe", "icon": "☕"})
        self.assertEqual(r.status_code, 200)
        self.assertIn("name", r.context["form"].errors)


class CategoryDeleteTests(CategoryAdminBase):
    def test_unused_category_confirm_then_delete(self):
        url = reverse("category_delete", args=[self.cat.pk])
        self.assertContains(self.client.get(url), "Yes, delete")
        self.assertRedirects(self.client.post(url), reverse("category_list"))
        self.assertFalse(MarkCategory.objects.filter(pk=self.cat.pk).exists())

    def test_category_in_use_shows_message_instead_of_error(self):
        self.add_mark()
        r = self.client.post(reverse("category_delete", args=[self.cat.pk]), follow=True)
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "1 mark still use it")
        self.assertTrue(MarkCategory.objects.filter(pk=self.cat.pk).exists())
        self.assertEqual(Mark.objects.count(), 1)

    def test_get_on_category_in_use_does_not_offer_confirmation(self):
        self.add_mark()
        r = self.client.get(reverse("category_delete", args=[self.cat.pk]), follow=True)
        self.assertNotContains(r, "Yes, delete")
        self.assertContains(r, "so it can't be deleted")

    def test_edit_page_hides_delete_button_when_in_use(self):
        self.add_mark()
        r = self.client.get(reverse("category_update", args=[self.cat.pk]))
        self.assertNotContains(r, reverse("category_delete", args=[self.cat.pk]))
        self.assertContains(r, "Used by 1 mark")


class CategoriesLinkTests(Base):
    def test_staff_see_link_on_marks_page(self):
        self.client.login(username="adm", password="pass12345")
        self.assertContains(self.client.get(reverse("mark_list")), f'href="{reverse("category_list")}"')

    def test_users_do_not(self):
        self.client.login(username="u1", password="pass12345")
        self.assertNotContains(self.client.get(reverse("mark_list")), f'href="{reverse("category_list")}"')
