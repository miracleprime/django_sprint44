from django.shortcuts import render, get_object_or_404, redirect
from django.utils import timezone
from django.core.paginator import Paginator
from django.contrib.auth.decorators import login_required
from django.http import HttpResponseForbidden
from django.urls import reverse
from .models import Post, Category
from .forms import PostForm, CommentForm
from django.contrib.auth import get_user_model
from django.contrib import messages
from .forms import UserRegistrationForm, ProfileForm
from django.contrib.auth import login
from django.http import Http404


User = get_user_model()


def paginate_qs(request, queryset, per_page):
    paginator = Paginator(queryset, per_page)
    page_number = request.GET.get('page')
    return paginator.get_page(page_number)


def index(request):
    posts = (
        Post.objects.select_related('category', 'author', 'location')
        .filter(
            is_published=True,
            pub_date__lte=timezone.now(),
            category__is_published=True
        )
        .order_by('-pub_date')
    )
    paginator = Paginator(posts, 5)
    page_number = request.GET.get('page')
    page_obj = paginator.get_page(page_number)
    return render(request, 'blog/index.html', {'page_obj': page_obj})



def category_posts(request, category_slug):
    category = get_object_or_404(Category, slug=category_slug)
    if not category.is_published:
        raise Http404
    posts_qs = Post.objects.select_related('author', 'location').filter(
        category=category,
        is_published=True,
        pub_date__lte=timezone.now()
    ).order_by('-pub_date')
    page_obj = paginate_qs(request, posts_qs, per_page=10)
    return render(request, 'blog/category.html', {'category': category, 'page_obj': page_obj})


def post_detail(request, pk):
    post = get_object_or_404(
        Post.objects.select_related('category', 'author', 'location'),
        pk=pk
    )

    if (
        not post.is_published
        or post.pub_date > timezone.now()
        or (post.category and not post.category.is_published)
    ) and request.user != post.author:
        raise Http404

    comment_form = CommentForm()
    comments = post.comments.all().order_by('created_at')

    return render(
        request,
        'blog/detail.html',
        {
            'post': post,
            'comment_form': comment_form,
            'comments': comments
        }
    )




@login_required
def create_post(request):
    if request.method == 'POST':
        form = PostForm(request.POST, request.FILES)
        if form.is_valid():
            post = form.save(commit=False)
            post.author = request.user
            post.save()
            messages.success(request, 'Публикация создана')
            return redirect('blog:profile', username=request.user.username)
    else:
        form = PostForm()
    return render(request, 'blog/create.html', {'form': form})


@login_required
def edit_post(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    if post.author != request.user:
        return redirect('blog:post_detail', post_id=post.pk)
    if request.method == 'POST':
        form = PostForm(request.POST, request.FILES, instance=post)
        if form.is_valid():
            form.save()
            messages.success(request, 'Публикация обновлена')
            return redirect('blog:post_detail', post_id=post.pk)
    else:
        form = PostForm(instance=post)
    return render(request, 'blog/create.html', {'form': form, 'post': post})


@login_required
def delete_post(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    if post.author != request.user:
        return redirect('blog:post_detail', post_id=post.pk)
    if request.method == 'POST':
        post.delete()
        messages.success(request, 'Публикация удалена')
        return redirect('blog:profile', username=request.user.username)
    return render(request, 'blog/delete_post_confirm.html', {'post': post})


@login_required
def add_comment(request, post_id):
    post = get_object_or_404(Post, pk=post_id)
    if request.method != 'POST':
        return redirect('blog:post_detail', post_id=post.pk)
    form = CommentForm(request.POST)
    if form.is_valid():
        comment = form.save(commit=False)
        comment.post = post
        comment.author = request.user
        comment.save()
        messages.success(request, 'Комментарий добавлен')
    return redirect('blog:post_detail', post_id=post.pk)


@login_required
def edit_comment(request, post_id, comment_id):
    comment = get_object_or_404(Comment, pk=comment_id, post__pk=post_id)
    if comment.author != request.user:
        return redirect('blog:post_detail', post_id=post_id)
    if request.method == 'POST':
        form = CommentForm(request.POST, instance=comment)
        if form.is_valid():
            form.save()
            messages.success(request, 'Комментарий обновлён')
            return redirect('blog:post_detail', post_id=post_id)
    else:
        form = CommentForm(instance=comment)
    return render(request, 'blog/edit_comment.html', {'form': form, 'comment': comment})


@login_required
def delete_comment(request, post_id, comment_id):
    comment = get_object_or_404(Comment, pk=comment_id, post__pk=post_id)
    if comment.author != request.user:
        return redirect('blog:post_detail', post_id=post_id)
    if request.method == 'POST':
        comment.delete()
        messages.success(request, 'Комментарий удалён')
        return redirect('blog:post_detail', post_id=post_id)
    return render(request, 'blog/delete_comment_confirm.html', {'comment': comment})


def profile_view(request, username):
    user = get_object_or_404(User, username=username)
    posts_qs = Post.objects.filter(author=user).order_by('-pub_date')
    if request.user != user:
        posts_qs = posts_qs.filter(
            is_published=True, pub_date__lte=timezone.now(),
            category__is_published=True
        )
    page_obj = paginate_qs(request, posts_qs, per_page=10)
    return render(request, 'blog/profile.html', {'profile_user': user, 'page_obj': page_obj})


def register_view(request):
    if request.method == 'POST':
        form = UserRegistrationForm(request.POST)
        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect('blog:profile', username=user.username)
    else:
        form = UserRegistrationForm()
    return render(request, 'auth/registration.html', {'form': form})


@login_required
def edit_profile(request, username):
    if request.user.username != username:
        return redirect('blog:profile', username=username)
    if request.method == 'POST':
        form = ProfileForm(request.POST, instance=request.user)
        if form.is_valid():
            form.save()
            messages.success(request, 'Профиль обновлён')
            return redirect('blog:profile', username=request.user.username)
    else:
        form = ProfileForm(instance=request.user)
    return render(request, 'auth/edit_profile.html', {'form': form})



