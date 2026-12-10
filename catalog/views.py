# catalog/views.py
from django.urls import reverse_lazy
from django.views.generic import (
    ListView, DetailView, CreateView, UpdateView, DeleteView, TemplateView, View,
)
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.core.exceptions import PermissionDenied
from django.utils.decorators import method_decorator
from django.views.decorators.cache import cache_page
from django.shortcuts import render, get_object_or_404, redirect

from .forms import ProductForm
from .models import Product, ContactInfo, Category
from .services import get_products_by_category_cached
from blog.models import Blog


@method_decorator(cache_page(60 * 5), name="dispatch")
class ProductDetailView(LoginRequiredMixin, DetailView):
    model = Product
    template_name = "catalog/product_detail.html"
    context_object_name = "product"


class ProductCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    model = Product
    form_class = ProductForm
    template_name = "catalog/product_form.html"
    permission_required = "catalog.add_product"
    raise_exception = True
    success_url = reverse_lazy("catalog:all_products")

    def form_valid(self, form):
        # Задание 2: автопривязка владельца
        form.instance.owner = self.request.user
        return super().form_valid(form)


class ProductUpdateView(LoginRequiredMixin, UpdateView):
    model = Product
    form_class = ProductForm
    template_name = "catalog/product_form.html"
    success_url = reverse_lazy("catalog:all_products")

    def dispatch(self, request, *args, **kwargs):
        # Редактировать может владелец или модератор (право change_product)
        product = self.get_object()
        is_owner = product.owner_id == request.user.id
        is_moderator = request.user.has_perm("catalog.change_product")
        if not (is_owner or is_moderator):
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)


class ProductDeleteView(LoginRequiredMixin, DeleteView):
    model = Product
    template_name = "catalog/product_delete.html"  # было product_confirm_delete.html
    success_url = reverse_lazy("catalog:all_products")

    def dispatch(self, request, *args, **kwargs):
        product = self.get_object()
        # Задание 1+2: владелец или модератор (право delete_product)
        if product.owner != request.user and not request.user.has_perm("catalog.delete_product"):
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)


class ProductUnpublishView(LoginRequiredMixin, PermissionRequiredMixin, View):
    # Задание 1: отмена публикации — только POST
    permission_required = "catalog.can_unpublish_product"
    raise_exception = True

    def post(self, request, pk):
        product = get_object_or_404(Product, pk=pk)
        product.is_published = False
        product.save()
        return redirect("catalog:product_detail", pk=product.pk)


class ContactsView(TemplateView):
    template_name = "catalog/contacts.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Берём единственную запись с контактами (или None, если ещё не создана)
        context["contact"] = ContactInfo.objects.first()
        return context


def catalog_view(request):
    categories = Category.objects.all()
    products = Product.objects.filter(is_active=True, is_published=True).order_by("-created_at")[:4]

    context = {
        "categories": categories,
        "products": products,
    }
    return render(request, "catalog/catalog.html", context)


def category_detail_view(request, identifier):
    """
    Принимает ID или slug категории и отдаёт список её продуктов.
    Данные берёт из сервиса с низкоуровневым кешированием.
    """
    if identifier.isdigit():
        category = get_object_or_404(Category, pk=identifier)
    else:
        category = get_object_or_404(Category, slug=identifier)

    products = get_products_by_category_cached(category)

    return render(
        request,
        "catalog/category_detail.html",
        {"category": category, "products": products},
    )


class AllProductsView(ListView):
    model = Product
    template_name = "catalog/product_list.html"  # было all_products.html
    context_object_name = "products"
    queryset = Product.objects.filter(is_active=True, is_published=True)
    paginate_by = 6


class ProductListView(ListView):
    model = Product
    template_name = "catalog/home.html"
    context_object_name = "latest_products"

    def get_queryset(self):
        # Только товары в продаже и опубликованные, последние 5
        return Product.objects.filter(is_active=True, is_published=True).order_by("-created_at")[:5]

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        # Последние 3 опубликованные статьи блога для главной
        context["latest_articles"] = Blog.objects.filter(is_published=True).order_by("-created_at")[:3]
        return context
