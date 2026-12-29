from django import forms
from django.contrib.auth import get_user_model
from django.db.models import Q
from django.utils import timezone

from .models import Category, Comment, Location, Post

User = get_user_model()


class PostAdminForm(forms.ModelForm):
    class Meta:
        model = Post
        fields = (
            'title', 'text', 'pub_date', 'author', 'category', 'location',
            'image', 'is_published',
        )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['pub_date'].required = False
        self.fields['pub_date'].help_text = (
            'Оставьте поле пустым для публикации сейчас. '
            'Для отложенной публикации укажите будущее время (Саратов).'
        )

    def clean_pub_date(self):
        pub_date = self.cleaned_data['pub_date']
        current_date = timezone.now()
        if pub_date is None:
            return current_date
        pub_minute = pub_date.replace(second=0, microsecond=0)
        if self.instance.pk:
            old_date = self.instance.pub_date
            if 'pub_date' not in self.changed_data or (
                pub_date == pub_minute
                and pub_minute == old_date.replace(second=0, microsecond=0)
            ):
                return old_date
        if pub_minute < current_date.replace(second=0, microsecond=0):
            raise forms.ValidationError(
                'Дата публикации не может быть в прошлом.'
            )
        return max(pub_date, current_date)


class PostForm(PostAdminForm):
    class Meta:
        model = Post
        fields = (
            'title', 'text', 'pub_date', 'category', 'location', 'image',
            'is_published',
        )
        widgets = {
            'pub_date': forms.DateTimeInput(
                format='%Y-%m-%dT%H:%M', attrs={'type': 'datetime-local'},
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['category'].queryset = Category.objects.filter(
            Q(is_published=True) | Q(pk=self.instance.category_id)
        )
        self.fields['location'].queryset = Location.objects.filter(
            Q(is_published=True) | Q(pk=self.instance.location_id)
        )


class CommentForm(forms.ModelForm):
    class Meta:
        model = Comment
        fields = ('text',)


class ProfileForm(forms.ModelForm):
    class Meta:
        model = User
        fields = ('username', 'first_name', 'last_name', 'email')
