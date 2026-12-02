# catalog/models.py
from django.conf import settings
from django.db import models
from django.utils.text import slugify
from django.utils import timezone


class Category(models.Model):
    name = models.CharField(max_length=200, verbose_name="Название категории")
    slug = models.SlugField(unique=True, blank=True, verbose_name="URL-ярлык")
    description = models.TextField(blank=True, null=True, verbose_name="Описание категории")
    image = models.ImageField(
        upload_to="categories/",
        blank=True,
        null=True,
        verbose_name="Изображение категории"
    )
    parent = models.ForeignKey(
        'self',
        null=True,
        blank=True,
        on_delete=models.SET_NULL,
        related_name='children',
        verbose_name="Родительская категория"
    )
    is_active = models.BooleanField(default=True, verbose_name="Активна")
    # Временно default=timezone.now, чтобы миграция прописала DEFAULT в БД
    created_at = models.DateTimeField(default=timezone.now, verbose_name="Дата создания")

    class Meta:
        verbose_name = "Категория"
        verbose_name_plural = "Категории"
        ordering = ['name']

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Product(models.Model):
    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        related_name='products',
        verbose_name="Категория"
    )
    name = models.CharField(max_length=300, verbose_name="Название товара")
    slug = models.SlugField(unique=True, blank=True, verbose_name="URL-ярлык")
    description = models.TextField(blank=True, null=True, verbose_name="Описание")
    image = models.ImageField(
        upload_to="products/",
        blank=True,
        null=True,
        verbose_name="Изображение товара"
    )
    price = models.DecimalField(max_digits=10, decimal_places=2, verbose_name="Цена")
    stock = models.PositiveIntegerField(default=0, verbose_name="Остаток на складе")
    is_active = models.BooleanField(default=True, verbose_name="В продаже")

    # Задание 1: статус публикации
    is_published = models.BooleanField("Опубликован", default=False,)

    # Задание 2: владелец продукта
    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name="Владелец",
        related_name="products",
    )

    # ВАЖНО: здесь тоже default=timezone.now (а не auto_now_add=True) — это исправит ошибку
    created_at = models.DateTimeField(default=timezone.now, verbose_name="Дата добавления")
    updated_at = models.DateTimeField(default=timezone.now, verbose_name="Дата обновления")

    class Meta:
        verbose_name = "Товар"
        verbose_name_plural = "Товары"
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['category', '-created_at']),
            models.Index(fields=['name']),
        ]
        permissions = [
            ("can_unpublish_product", "Может отменять публикацию продукта"),
        ]

    def save(self, *args, **kwargs):
        if not self.slug:
            base_slug = slugify(self.name)
            slug = base_slug
            counter = 1
            while Product.objects.filter(slug=slug).exists():
                slug = f"{base_slug}-{counter}"
                counter += 1
            self.slug = slug
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} ({self.price} ₽)"


class ProductImage(models.Model):
    """Дополнительные фотографии товара (галерея)."""

    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name="images",  # обращение: product.images.all()
        verbose_name="товар",
    )
    image = models.ImageField(
        upload_to="products/gallery/",
        verbose_name="фото",
    )
    description = models.CharField(
        max_length=200,
        blank=True,
        verbose_name="описание фото",
    )

    class Meta:
        verbose_name = "фото товара"
        verbose_name_plural = "фотографии товара"

    def __str__(self):
        return f"Фото для «{self.product.name}»"


class ContactInfo(models.Model):
    phone = models.CharField("Телефон", max_length=50, blank=True)
    email = models.EmailField("Email", blank=True)
    address = models.TextField("Адрес", blank=True)
    working_hours = models.CharField("Часы работы", max_length=100, blank=True)
    telegram = models.URLField("Telegram", blank=True)
    whatsapp = models.URLField("WhatsApp", blank=True)

    def __str__(self):
        return "Контактные данные"

    class Meta:
        verbose_name = "Контактные данные"
        verbose_name_plural = "Контактные данные"
