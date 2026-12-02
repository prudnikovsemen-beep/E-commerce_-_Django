# catalog/tests.py
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from catalog.models import Category, Product

User = get_user_model()


class ProductPermissionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        # Группа и права — через нашу же команду, чтобы не дублировать логику
        call_command("create_groups")

        cls.owner = User.objects.create_user(
            email="owner@example.com",
            password="qwerty12345",
        )
        cls.moderator = User.objects.create_user(
            email="moderator@example.com",
            password="qwerty12345",
        )
        cls.moderator.groups.add(Group.objects.get(name="Модератор продуктов"))
        cls.stranger = User.objects.create_user(
            email="stranger@example.com",
            password="qwerty12345",
        )

        cls.category = Category.objects.create(name="Камни")
        cls.product = Product.objects.create(
            name="Янтарь",
            price=1000,
            owner=cls.owner,
            category=cls.category,
            is_active=True,
            is_published=True,
        )

    def test_owner_can_edit_own_product(self):
        self.client.force_login(self.owner)
        response = self.client.get(
            reverse("catalog:product_update", args=[self.product.pk])
        )
        self.assertEqual(response.status_code, 200)

    def test_moderator_can_edit_any_product(self):
        self.client.force_login(self.moderator)
        response = self.client.get(
            reverse("catalog:product_update", args=[self.product.pk])
        )
        self.assertEqual(response.status_code, 200)

    def test_stranger_cannot_edit(self):
        self.client.force_login(self.stranger)
        response = self.client.get(
            reverse("catalog:product_update", args=[self.product.pk])
        )
        self.assertEqual(response.status_code, 403)

    def test_unpublished_product_hidden_from_list(self):
        Product.objects.create(
            name="Секретный камень",
            price=500,
            owner=self.owner,
            category=self.category,
            is_active=True,
            is_published=False,
        )
        self.client.force_login(self.stranger)
        response = self.client.get(reverse("catalog:product_list"))
        self.assertNotContains(response, "Секретный камень")
        self.assertContains(response, self.product.name)

    def test_unpublish_requires_permission(self):
        self.client.force_login(self.stranger)
        response = self.client.post(
            reverse("catalog:product_unpublish", args=[self.product.pk])
        )
        self.assertEqual(response.status_code, 403)

    def test_unpublish_via_post(self):
        self.client.force_login(self.moderator)
        response = self.client.post(
            reverse("catalog:product_unpublish", args=[self.product.pk])
        )
        self.product.refresh_from_db()
        self.assertFalse(self.product.is_published)
