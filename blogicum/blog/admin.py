from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin
from django.db.models import Count

from core.constants import POSTS_BY_PAGE
from .forms import PostAdminForm
from .models import Category, Comment, Location, Post, User

admin.site.unregister(User)


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_per_page = POSTS_BY_PAGE
    list_display = ('id', 'username', 'email', 'first_name',
                    'last_name', 'posts_count')
    search_fields = ('username', 'email')
    list_display_links = ('username', 'id')

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(
            _posts_count=Count('posts'),
        )

    @admin.display(
        description='Постов у пользователя', ordering='_posts_count',
    )
    def posts_count(self, obj):
        return obj._posts_count


@admin.action(description='Скрыть выбранные объекты', permissions=['change'])
def hide_selected(modeladmin, request, queryset):
    queryset.update(is_published=False)


@admin.action(description='Опубликовать выбранные объекты',
              permissions=['change'])
def publish_selected(modeladmin, request, queryset):
    queryset.update(is_published=True)


class PublicationAdmin(admin.ModelAdmin):
    list_per_page = POSTS_BY_PAGE
    actions = (hide_selected, publish_selected)


@admin.register(Post)
class PostAdmin(PublicationAdmin):
    form = PostAdminForm
    search_fields = ('text', )
    list_display = ('id', 'title', 'author', 'text', 'category',
                    'pub_date', 'location', 'is_published', 'created_at')
    list_display_links = ('title',)
    list_editable = ('category', 'is_published', 'location')
    list_filter = ('created_at', )
    empty_value_display = '-пусто-'


@admin.register(Category)
class CategoryAdmin(PublicationAdmin):
    search_fields = ('title', )
    list_display = ('pk', 'title', 'description', 'slug',
                    'is_published', 'created_at')
    list_editable = ('slug', 'is_published')
    list_filter = ('created_at', )
    empty_value_display = '-пусто-'


@admin.register(Location)
class LocationAdmin(PublicationAdmin):
    search_fields = ('name', )
    list_display = ('pk', 'name', 'is_published', 'created_at')
    list_editable = ('is_published', )
    list_filter = ('created_at', )
    empty_value_display = '-пусто-'


@admin.register(Comment)
class CommentAdmin(PublicationAdmin):
    list_display = ('id', 'text', 'post', 'author', 'created_at',
                    'is_published')
    list_editable = ('is_published',)
    list_filter = ('is_published', 'created_at')
    search_fields = ('text', 'author__username', 'post__title')
