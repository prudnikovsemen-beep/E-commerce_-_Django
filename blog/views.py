# blog/views.py
import re

from django.conf import settings
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.core.mail import send_mail
from django.core.cache import cache
from django.contrib import messages
from django.shortcuts import redirect, render
from django.urls import reverse_lazy
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView

from blog.models import Blog, BlogSettings
from blog.forms import ReviewForm
from blog import services
from catalog.models import Product


def my_view(request):
    # Попытка получить данные из кеша
    data = cache.get('my_key')

    # Если данные не найдены в кеше, выполняем вычисления и сохраняем результат в кеш
    if not data:
        data = 'some expensive computation'
        cache.set('my_key', data, 60 * 15)  # Кешируем данные на 15 минут

    return HttpResponse(data)


def home(request):
    latest_articles = Blog.objects.filter(is_published=True).order_by('-created_at')[:3]
    latest_products = Product.objects.all()[:4]
    return render(request, 'blog/home.html', {
        'latest_articles': latest_articles,
        'latest_products': latest_products,
    })


class BlogListView(ListView):
    model = Blog
    template_name = "blog/blog_list.html"

    def get_queryset(self):
        return Blog.objects.filter(is_published=True).order_by("-created_at")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["settings"] = BlogSettings.objects.first()
        # Средний рейтинг для каждой публикации из сервисного слоя
        context["ratings"] = {
            publication.pk: services.get_average_rating(publication)
            for publication in context["object_list"]
        }
        return context


class BlogArticleListView(BlogListView):
    def get_queryset(self):
        return Blog.objects.filter(is_published=True, type="article").order_by("-created_at")


class BlogVideoListView(BlogListView):
    def get_queryset(self):
        return Blog.objects.filter(is_published=True, type="video").order_by("-created_at")


class BlogDetailView(DetailView):
    model = Blog
    template_name = "blog/blog_detail.html"

    def get_object(self, queryset=None):
        obj = super().get_object(queryset)
        obj.views_count += 1
        obj.save(update_fields=["views_count"])
        self._congratulate_if_needed(obj)
        return obj

    def _find_related_products(self, title):
        words = re.findall(r"[а-яёА-ЯЁa-zA-Z]{4,}", title)
        matched_ids = set()
        for word in words:
            hits = Product.objects.filter(name__icontains=word)
            matched_ids.update(hits.values_list("pk", flat=True))
        return Product.objects.filter(pk__in=matched_ids)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        publication = self.object

        found = self._find_related_products(publication.title)
        in_stock = found.filter(stock__gt=0, is_active=True)[:6]
        context["products_carousel"] = in_stock
        context["show_carousel"] = in_stock.exists()

        # Данные отзывов — из сервисного слоя
        context["average_rating"] = services.get_average_rating(publication)
        context["reviews_count"] = services.get_reviews_count(publication)
        context["is_popular"] = services.is_popular(publication)
        context["reviews"] = publication.reviews.select_related("user")

        # Форма отзыва — только для зарегистрированных пользователей
        context["review_form"] = (
            ReviewForm() if self.request.user.is_authenticated else None
        )
        return context

    def post(self, request, *args, **kwargs):
        # Отзывы доступны только зарегистрированным пользователям
        if not request.user.is_authenticated:
            messages.error(request, "Оставлять отзывы могут только зарегистрированные пользователи.")
            return redirect("users:login")

        publication = self.get_object()
        form = ReviewForm(request.POST)
        if form.is_valid():
            services.create_review(
                request.user,
                publication,
                rating=form.cleaned_data["rating"],
                text=form.cleaned_data["text"],
            )
            messages.success(request, "Спасибо за отзыв!")
        return redirect("blog:blog_detail", pk=publication.pk)

    def _congratulate_if_needed(self, obj):
        if obj.views_count == 100:
            send_mail(
                subject="Поздравляем с достижением!",
                message=f'Статья «{obj.title}» набрала 100 просмотров!',
                from_email=settings.EMAIL_HOST_USER,
                recipient_list=[settings.EMAIL_HOST_USER],
            )


class BlogCreateView(LoginRequiredMixin, PermissionRequiredMixin, CreateView):
    model = Blog
    # порядок важен: сначала тип, потом видео (если тип = видео), потом остальное
    fields = ("title", "type", "video_url", "content", "preview", "is_published")
    template_name = "blog/blog_form.html"
    success_url = reverse_lazy("blog:blog_list")
    permission_required = "blog.add_blog"
    raise_exception = True


class BlogUpdateView(LoginRequiredMixin, PermissionRequiredMixin, UpdateView):
    model = Blog
    fields = ("title", "type", "video_url", "content", "preview", "is_published")
    template_name = "blog/blog_form.html"
    permission_required = "blog.change_blog"
    raise_exception = True

    def get_success_url(self):
        return reverse_lazy("blog:blog_detail", args=[self.object.pk])


class BlogDeleteView(LoginRequiredMixin, PermissionRequiredMixin, DeleteView):
    model = Blog
    template_name = "blog/blog_confirm_delete.html"
    success_url = reverse_lazy("blog:blog_list")
    permission_required = "blog.delete_blog"
    raise_exception = True
