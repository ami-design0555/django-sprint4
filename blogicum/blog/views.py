from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils.timezone import now
from django.views.decorators.http import require_http_methods, require_POST

from core.constants import POSTS_BY_PAGE
from .forms import CommentForm, PostForm, ProfileForm
from .models import Category, Comment, Post

User = get_user_model()


def public_posts_filter():
    return Q(
        is_published=True,
        pub_date__lte=now(),
        category__is_published=True,
    )


def filtered_select_posts(posts):
    return posts.filter(public_posts_filter())


def paginate(request, posts):
    return Paginator(posts, POSTS_BY_PAGE).get_page(request.GET.get('page'))


def posts_with_counts():
    return Post.objects.select_related(
        'author', 'category', 'location',
    ).annotate(
        comment_count=Count('comments', filter=Q(comments__is_published=True)),
    ).order_by('-pub_date', '-pk')


def visible_post(request, post_id):
    condition = public_posts_filter()
    if request.user.is_authenticated:
        condition |= Q(author=request.user)
    posts = Post.objects.select_related('author', 'category', 'location')
    return get_object_or_404(posts, condition, pk=post_id)


def can_comment(post):
    return (
        post.is_published and post.pub_date <= now()
        and post.category is not None
        and post.category.is_published
    )


def render_post_detail(request, post, form):
    return render(request, 'blog/detail.html', {
        'post': post,
        'form': form,
        'comments': post.comments.filter(
            is_published=True,
        ).select_related('author'),
        'can_comment': can_comment(post),
    })


def index(request):
    posts = filtered_select_posts(posts_with_counts())
    return render(request, 'blog/index.html', {
        'page_obj': paginate(request, posts),
    })


def post_detail(request, post_id):
    post = visible_post(request, post_id)
    return render_post_detail(request, post, CommentForm())


def category_posts(request, category_slug):
    category = get_object_or_404(
        Category, slug=category_slug, is_published=True,
    )
    posts = filtered_select_posts(posts_with_counts()).filter(
        category=category,
    )
    return render(request, 'blog/category.html', {
        'page_obj': paginate(request, posts), 'category': category,
    })


def profile(request, username):
    profile_user = get_object_or_404(User, username=username)
    posts = posts_with_counts().filter(author=profile_user)
    if request.user != profile_user:
        posts = filtered_select_posts(posts)
    return render(request, 'blog/profile.html', {
        'profile': profile_user, 'page_obj': paginate(request, posts),
    })


@login_required
@require_http_methods(['GET', 'POST'])
def edit_profile(request):
    form = ProfileForm(request.POST or None, instance=request.user)
    if form.is_valid():
        form.save()
        return redirect('blog:profile', username=request.user.username)
    return render(request, 'blog/user.html', {'form': form})


@login_required
@require_http_methods(['GET', 'POST'])
def create_post(request):
    form = PostForm(request.POST or None, request.FILES or None)
    if form.is_valid():
        post = form.save(commit=False)
        post.author = request.user
        post.save()
        return redirect('blog:profile', username=request.user.username)
    return render(request, 'blog/create.html', {'form': form})


@login_required
@require_http_methods(['GET', 'POST'])
def edit_post(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    if post.author != request.user:
        return redirect('blog:post_detail', post_id=post.pk)
    form = PostForm(request.POST or None, request.FILES or None, instance=post)
    if form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id=post.pk)
    return render(request, 'blog/create.html', {'form': form})


@login_required
@require_http_methods(['GET', 'POST'])
def delete_post(request, post_id):
    post = get_object_or_404(Post, pk=post_id, author=request.user)
    if request.method == 'POST':
        post.delete()
        return redirect('blog:index')
    form = PostForm(instance=post)
    return render(request, 'blog/create.html', {'form': form})


@login_required
@require_POST
def add_comment(request, post_id):
    post = visible_post(request, post_id)
    if not can_comment(post):
        raise Http404
    form = CommentForm(request.POST)
    if form.is_valid():
        comment = form.save(commit=False)
        comment.post = post
        comment.author = request.user
        comment.save()
        return redirect('blog:post_detail', post_id=post.pk)
    return render_post_detail(request, post, form)


@login_required
@require_http_methods(['GET', 'POST'])
def edit_comment(request, post_id, comment_id):
    post = visible_post(request, post_id)
    comment = get_object_or_404(
        Comment, pk=comment_id, post=post, author=request.user,
        is_published=True,
    )
    form = CommentForm(request.POST or None, instance=comment)
    if form.is_valid():
        form.save()
        return redirect('blog:post_detail', post_id=post.pk)
    return render(request, 'blog/comment.html', {
        'comment': comment, 'form': form,
    })


@login_required
@require_http_methods(['GET', 'POST'])
def delete_comment(request, post_id, comment_id):
    post = visible_post(request, post_id)
    comment = get_object_or_404(
        Comment, pk=comment_id, post=post, author=request.user,
        is_published=True,
    )
    if request.method == 'POST':
        comment.delete()
        return redirect('blog:post_detail', post_id=post.pk)
    return render(request, 'blog/comment.html', {'comment': comment})
