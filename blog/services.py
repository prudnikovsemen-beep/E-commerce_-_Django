#blog/services.py — для логики по статьям, видео блога
from django.db.models import Avg, Count

from .models import Review

# Порог популярности: средний рейтинг не ниже 4.0
POPULARITY_THRESHOLD = 4.0
# Минимум отзывов, чтобы считать рейтинг надёжным
MIN_REVIEWS = 1


def get_average_rating(publication) -> float:
    """Средний рейтинг публикации. Без отзывов — 0.0."""
    avg = publication.reviews.aggregate(avg=Avg("rating"))["avg"]
    return round(avg, 2) if avg is not None else 0.0


def get_reviews_count(publication) -> int:
    """Количество отзывов на публикацию."""
    return publication.reviews.count()


def is_popular(publication, threshold: float = POPULARITY_THRESHOLD) -> bool:
    """Публикация популярна, если средний рейтинг высокий
    и отзывов достаточно, чтобы им доверять."""
    data = publication.reviews.aggregate(avg=Avg("rating"), total=Count("id"))
    return (
        data["total"] >= MIN_REVIEWS
        and data["avg"] is not None
        and data["avg"] >= threshold
    )


def create_review(user, publication, *, rating: int, text: str) -> Review:
    """Создание/обновление отзыва. Только для зарегистрированных пользователей."""
    if not user.is_authenticated:
        raise PermissionError("Оставлять отзывы могут только зарегистрированные пользователи.")

    review, created = Review.objects.get_or_create(
        user=user,
        publication=publication,
        defaults={"rating": rating, "text": text},
    )
    if not created:
        review.rating = rating
        review.text = text
        review.save()
    return review


def get_popular_publications():
    """Список популярных публикаций — пригодится для главной или блока 'Популярное'."""
    return (
        Blog.objects.filter(is_published=True)
        .annotate(avg_rating=Avg("reviews__rating"), reviews_total=Count("reviews"))
        .filter(avg_rating__gte=POPULARITY_THRESHOLD, reviews_total__gte=MIN_REVIEWS)
        .order_by("-avg_rating")
    )
