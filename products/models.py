# products/models.py
from django.conf import settings
from django.db import models


class Category(models.Model):
    name = models.CharField("Название", max_length=100)

    def __str__(self):
        return self.name


class Product(models.Model):
    PUBLISH_STATUS = [
        ("draft", "Черновик"),
        ("published", "Опубликовано"),
        ("canceled", "Публикация отменена"),
    ]

    name = models.CharField("Название", max_length=200)
    description = models.TextField("Описание")
    price = models.DecimalField("Цена", max_digits=10, decimal_places=2)
    image = models.ImageField("Изображение", upload_to="products/", blank=True, null=True)
    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        verbose_name="Категория",
        null=True,
        blank=True,
    )

    # Задание 1: статус публикации
    is_published = models.BooleanField(
        "Опубликован",
        default=False,  # False = не опубликован, что и требуется по заданию
    )

    # Задание 2: владелец продукта
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Владелец",
        related_name="products",
    )

    class Meta:
        permissions = [
            ("can_unpublish_product", "Может отменять публикацию продукта"),
        ]

    def __str__(self):
        return self.name
