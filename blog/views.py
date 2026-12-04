# blog/views.py
import re
from django.conf import settings
from django.contrib.auth.mixins import LoginRequiredMixin, PermissionRequiredMixin
from django.core.mail import send_mail
from django.shortcuts import render
from django.urls import reverse_lazy
from django.views.generic import ListView, DetailView, CreateView, UpdateView, DeleteView
from blog.models import Blog, BlogSettings
from catalog.models import Product
from django.core.cache import cache
from django.http import HttpResponse

def my_view(request):
    # Попытка получить данные из кеша
    data = cache.get('my_key')

    # Если данные не найдены в кеше, выполняем вычисления и сохраняем результат в кеш
    if not data:
        data = 'some expensive computation'
        cache.set('my_key', data, 60 * 15)  # Кешируем данные на 15 минут

    # Возвращаем ответ с данными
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
        return context


class BlogArticleListView(ListView):
    model = Blog
    template_name = "blog/blog_list.html"

    def get_queryset(self):
        return Blog.objects.filter(is_published=True, type="article").order_by("-created_at")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["settings"] = BlogSettings.objects.first()
        return context


class BlogVideoListView(ListView):
    model = Blog
    template_name = "blog/blog_list.html"

    def get_queryset(self):
        # ВИДЕО: только публикации типа "видео"
        return Blog.objects.filter(is_published=True, type="video").order_by("-created_at")

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["settings"] = BlogSettings.objects.first()
        return context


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
        found = self._find_related_products(self.object.title)
        in_stock = found.filter(stock__gt=0, is_active=True)[:6]
        context["products_carousel"] = in_stock
        context["show_carousel"] = in_stock.exists()
        return context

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
