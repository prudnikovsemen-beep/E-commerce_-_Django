# blog/tests.py
import tempfile
from io import BytesIO

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from PIL import Image

from blog.models import Blog

User = get_user_model()


def make_test_image():
    """Минимальный PNG для обязательного поля preview."""
    buf = BytesIO()
    image = Image.new("RGB", (10, 10), color="white")
    image.save(buf, format="PNG")
    return SimpleUploadedFile("test.png", buf.getvalue(), content_type="image/png")


@override_settings(MEDIA_ROOT=tempfile.mkdtemp())
class BlogPermissionTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.editor = User.objects.create_user(
            email="editor@example.com",
            password="qwerty12345",
        )
        cls.editor.user_permissions.add(
            Permission.objects.get(codename="add_blog"),
            Permission.objects.get(codename="change_blog"),
            Permission.objects.get(codename="delete_blog"),
        )

        cls.stranger = User.objects.create_user(
            email="stranger@example.com",
            password="qwerty12345",
        )

        cls.published = Blog.objects.create(
            title="Как выбрать янтарь",
            content="Текст статьи",
            preview=make_test_image(),
            is_published=True,
            type="article",
        )
        cls.unpublished = Blog.objects.create(
            title="Черновик про малахит",
            content="Ещё не готово",
            preview=make_test_image(),
            is_published=False,
            type="article",
        )

    def test_stranger_cannot_create(self):
        self.client.force_login(self.stranger)
        response = self.client.get(reverse("blog:blog_create"))
        self.assertEqual(response.status_code, 403)

    def test_editor_can_create(self):
        self.client.force_login(self.editor)
        response = self.client.get(reverse("blog:blog_create"))
        self.assertEqual(response.status_code, 200)

    def test_stranger_cannot_edit(self):
        self.client.force_login(self.stranger)
        response = self.client.get(
            reverse("blog:blog_update", args=[self.published.pk])
        )
        self.assertEqual(response.status_code, 403)

    def test_editor_can_edit_any_article(self):
        self.client.force_login(self.editor)
        response = self.client.get(
            reverse("blog:blog_update", args=[self.published.pk])
        )
        self.assertEqual(response.status_code, 200)

    def test_stranger_cannot_delete(self):
        self.client.force_login(self.stranger)
        response = self.client.get(
            reverse("blog:blog_delete", args=[self.published.pk])
        )
        self.assertEqual(response.status_code, 403)

    def test_unpublished_article_hidden_from_list(self):
        self.client.force_login(self.stranger)
        response = self.client.get(reverse("blog:blog_list"))
        self.assertNotContains(response, "Черновик про малахит")
        self.assertContains(response, "Как выбрать янтарь")

