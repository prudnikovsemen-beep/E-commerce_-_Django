# blog/forms.py
import re

from django import forms

from .models import Review

FORBIDDEN_WORDS = [
    "казино",
    "криптовалюта",
    "крипта",
    "биржа",
    "дешево",
    "бесплатно",
    "обман",
    "полиция",
    "радар",
    "блять",
    "сука",
    "рашка",
]


def validate_no_forbidden_words(value: str):
    lowered = value.lower()
    for word in FORBIDDEN_WORDS:
        if re.search(rf"\b{re.escape(word)}\b", lowered):
            raise forms.ValidationError(
                "В отзыве есть запрещённые слова. Пожалуйста, переформулируйте."
            )


class ReviewForm(forms.ModelForm):
    class Meta:
        model = Review
        fields = ("rating", "text")
        widgets = {
            "rating": forms.Select(choices=Review.RATING_CHOICES),
            "text": forms.Textarea(attrs={"rows": 3, "placeholder": "Ваш отзыв..."}),
        }

    def clean_text(self):
        text = self.cleaned_data["text"]
        validate_no_forbidden_words(text)
        return text
