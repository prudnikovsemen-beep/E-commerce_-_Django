# #catalog/management/commands/create_groups.py
from django.contrib.auth.models import Group, Permission
from django.contrib.contenttypes.models import ContentType
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Создаёт группу модераторов товаров и назначает права"

    def handle(self, *args, **options):
        group, _ = Group.objects.get_or_create(
            name="Модератор продуктов"
        )
        content_type = ContentType.objects.get(
            app_label="catalog",
            model="product",
        )
        permissions = Permission.objects.filter(
            content_type=content_type,
            codename__in=(
                "change_product",
                "delete_product",
                "can_unpublish_product",
            ),
        )
        group.permissions.set(permissions)
        self.stdout.write(self.style.SUCCESS("Группа и права созданы"))
