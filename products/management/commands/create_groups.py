# products/management/commands/create_groups.py
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Создаёт группы «Модератор продуктов» и «Контент-менеджер» с правами"

    def handle(self, *args, **options):
        # --- Модератор продуктов ---
        moderators, created = Group.objects.get_or_create(name="Модератор продуктов")
        ct = ContentType.objects.get(app_label="products", model="product")
        can_unpublish = Permission.objects.get(
            content_type=ct, codename="can_unpublish_product"
        )
        can_delete = Permission.objects.get(
            content_type=ct, codename="delete_product"
        )
        moderators.permissions.add(can_unpublish, can_delete)

        # --- Контент-менеджер (задание 3) ---
        managers, created = Group.objects.get_or_create(name="Контент-менеджер")
        blog_ct = ContentType.objects.get(app_label="blog", model="blogentry")
        for action in ("add", "change", "delete"):
            perm = Permission.objects.get(
                content_type=blog_ct, codename=f"{action}_blogentry"
            )
            managers.permissions.add(perm)

        self.stdout.write("Группы и права созданы")
