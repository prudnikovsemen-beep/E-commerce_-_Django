#catalog/services.py для логики по товарам
from django.core.cache import cache

from .models import Product, Category


def get_products_by_category(category: Category):
    """Возвращает список всех продуктов указанной категории (без кеша)."""
    return Product.objects.filter(category=category, is_active=True, is_published=True)


def get_products_by_category_cached(category: Category):
    """
    Список продуктов категории с низкоуровневым кешированием.
    Ключ: category_{id}, TTL: 300 секунд (5 минут).
    """
    cache_key = f"category_{category.pk}"
    products = cache.get(cache_key)

    if products is None:
        products = list(get_products_by_category(category))
        cache.set(cache_key, products, timeout=300)

    return products
