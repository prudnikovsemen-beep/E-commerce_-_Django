# blog/test_reviews.py
from django.contrib.auth import get_user_model
from django.contrib.auth.models import AnonymousUser
from django.test import TestCase
from django.urls import reverse

from blog.models import Blog, Review
from blog import services
from blog.forms import ReviewForm

User = get_user_model()


class SetUpMixin:
    """Общая подготовка данных для всех тестов."""

    @classmethod
    def setUpTestData(cls):
        # В вашем проекте пользователь идентифицируется по email,
        # а не по username — создаём через email
        cls.user = User.objects.create_user(
            email="testuser@example.com",
            password="test12345",
        )
        cls.article = Blog.objects.create(
            title="Статья об огранке",
            content="<p>Текст статьи</p>",
            type="article",
        )
        cls.video = Blog.objects.create(
            title="Видео про аметисты",
            content="<p>Описание</p>",
            type="video",
            video_url="https://rutube.ru/play/embed/test/",
        )

    def create_review(self, user, publication, rating, text="Хороший материал"):
        return Review.objects.create(user=user, publication=publication, rating=rating, text=text)


class ReviewModelTests(SetUpMixin, TestCase):
    """Тесты модели Review."""

    def test_review_str(self):
        review = self.create_review(self.user, self.article, 5, "Отлично")
        self.assertEqual(str(review), f"{self.user} → {self.article} (5/5)")

    def test_user_cannot_leave_two_reviews_on_same_publication(self):
        self.create_review(self.user, self.article, 5)
        with self.assertRaises(Exception):
            self.create_review(self.user, self.article, 3)

    def test_user_can_review_article_and_video_separately(self):
        # Один пользователь может оставить отзыв и на статью, и на видео
        self.create_review(self.user, self.article, 5)
        self.create_review(self.user, self.video, 4)
        self.assertEqual(Review.objects.filter(user=self.user).count(), 2)

    def test_reviews_related_name(self):
        self.create_review(self.user, self.article, 4)
        self.assertEqual(self.article.reviews.count(), 1)
        self.assertEqual(self.user.reviews.count(), 1)


class ServiceLayerTests(SetUpMixin, TestCase):
    """Тесты сервисного слоя."""

    def test_average_rating_no_reviews(self):
        self.assertEqual(services.get_average_rating(self.article), 0.0)

    def test_average_rating_single_value(self):
        self.create_review(self.user, self.article, 5)
        self.assertEqual(services.get_average_rating(self.article), 5.0)

    def test_average_rating_rounding(self):
        # (5 + 4 + 4) / 3 = 4.33
        other = User.objects.create_user(email="other@example.com", password="test12345")
        third = User.objects.create_user(email="third@example.com", password="test12345")
        self.create_review(self.user, self.article, 5)
        self.create_review(other, self.article, 4)
        self.create_review(third, self.article, 4)
        self.assertEqual(services.get_average_rating(self.article), 4.33)

    def test_average_rating_counts_only_target_publication(self):
        # Отзыв на видео не влияет на средний рейтинг статьи
        self.create_review(self.user, self.video, 1)
        self.assertEqual(services.get_average_rating(self.article), 0.0)

    def test_reviews_count(self):
        self.create_review(self.user, self.article, 5)
        self.assertEqual(services.get_reviews_count(self.article), 1)
        self.assertEqual(services.get_reviews_count(self.video), 0)

    def test_is_popular_false_without_reviews(self):
        self.assertFalse(services.is_popular(self.article))

    def test_is_popular_false_with_low_rating(self):
        self.create_review(self.user, self.article, 3)
        self.assertFalse(services.is_popular(self.article))

    def test_is_popular_true_with_high_rating(self):
        self.create_review(self.user, self.article, 5)
        self.assertTrue(services.is_popular(self.article))

    def test_create_review(self):
        review = services.create_review(
            self.user, self.article, rating=5, text="Супер"
        )
        self.assertEqual(review.user, self.user)
        self.assertEqual(review.publication, self.article)
        self.assertEqual(review.rating, 5)

    def test_create_review_updates_existing(self):
        # Повторный отзыв того же пользователя обновляет старый, а не дублирует
        services.create_review(self.user, self.article, rating=3, text="норм")
        services.create_review(self.user, self.article, rating=5, text="отлично")
        self.assertEqual(Review.objects.filter(user=self.user, publication=self.article).count(), 1)
        review = Review.objects.get(user=self.user, publication=self.article)
        self.assertEqual(review.rating, 5)
        self.assertEqual(review.text, "отлично")

    def test_create_review_rejects_anonymous(self):
        with self.assertRaises(PermissionError):
            services.create_review(
                AnonymousUser(), self.article, rating=5, text="аноним"
            )


class ReviewFormTests(SetUpMixin, TestCase):
    """Тесты формы, включая фильтр запрещённых слов."""

    def test_valid_form(self):
        form = ReviewForm(data={"rating": 5, "text": "Полезная статья!"})
        self.assertTrue(form.is_valid())

    def test_forbidden_word_rejected(self):
        form = ReviewForm(data={"rating": 5, "text": "Это просто казино, а не блог"})
        self.assertFalse(form.is_valid())
        self.assertIn("text", form.errors)

    def test_forbidden_word_case_insensitive(self):
        # Слово с заглавной буквы тоже ловится
        form = ReviewForm(data={"rating": 4, "text": "Всё БЕСПЛАТНО тут"})
        self.assertFalse(form.is_valid())

    def test_clean_word_is_allowed(self):
        # Похожее, но чистое слово проходит (проверка \b в регэкспе)
        form = ReviewForm(data={"rating": 5, "text": "Биржевая тема раскрыта хорошо"})
        self.assertTrue(form.is_valid())


class ReviewViewTests(SetUpMixin, TestCase):
    """Тесты представления: доступ и создание отзывов."""

    def test_detail_page_shows_rating(self):
        self.create_review(self.user, self.article, 5)
        response = self.client.get(reverse("blog:blog_detail", args=[self.article.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "5,0")
        self.assertContains(response, "5/5")

    def test_anonymous_sees_login_link_not_form(self):
        response = self.client.get(reverse("blog:blog_detail", args=[self.article.pk]))
        self.assertNotContains(response, "Оставить отзыв")
        self.assertContains(response, "Войти")

    def test_anonymous_cannot_post_review(self):
        response = self.client.post(
            reverse("blog:blog_detail", args=[self.article.pk]),
            data={"rating": 5, "text": "попытка анонима"},
        )
        # Анонима редиректит на логин, отзыв не создаётся
        self.assertEqual(response.status_code, 302)
        self.assertEqual(Review.objects.count(), 0)

    def test_logged_in_user_can_post_review(self):
        self.client.force_login(self.user)
        response = self.client.post(
            reverse("blog:blog_detail", args=[self.article.pk]),
            data={"rating": 4, "text": "Хорошая статья"},
        )
        self.assertRedirects(
            response,
            reverse("blog:blog_detail", args=[self.article.pk]),
        )
        self.assertEqual(Review.objects.count(), 1)
        review = Review.objects.first()
        self.assertEqual(review.user, self.user)
        self.assertEqual(review.rating, 4)

    def test_post_review_with_forbidden_word_rejected(self):
        self.client.force_login(self.user)
        self.client.post(
            reverse("blog:blog_detail", args=[self.article.pk]),
            data={"rating": 5, "text": "Крипта в подарок"},
        )
        # Форма не прошла валидацию — отзыв не создан
        self.assertEqual(Review.objects.count(), 0)

    def test_popular_badge_shown(self):
        self.create_review(self.user, self.article, 5)
        response = self.client.get(reverse("blog:blog_detail", args=[self.article.pk]))
        self.assertContains(response, "Популярная публикация")
