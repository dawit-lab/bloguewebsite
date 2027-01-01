"""
Views for the public blog and the staff-only studio dashboard.
"""
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.views.decorators.http import require_POST

from .forms import CommentForm
from .models import Category, Comment, Post, Tag
from .stats import get_blog_stats

POSTS_PER_PAGE = 6


def paginate(request, queryset, per_page=POSTS_PER_PAGE):
    """Paginate a queryset safely from the ?page= query parameter."""
    paginator = Paginator(queryset, per_page)
    return paginator.get_page(request.GET.get('page'))


def post_detail_context(post, form=None):
    """Build the shared context for rendering a post detail page."""
    comments = post.comments.filter(is_approved=True)
    related_posts = (
        Post.objects.published()
        .filter(category=post.category)
        .exclude(pk=post.pk)
        .with_card_data()[:3]
    )
    return {
        'post': post,
        'comments': comments,
        'comment_count': comments.count(),
        'form': form or CommentForm(),
        'related_posts': related_posts,
    }


def get_public_or_staff_post(request, slug):
    """Public users only see published posts; staff can preview drafts too."""
    base = Post.objects.all() if request.user.is_staff else Post.objects.published()
    return get_object_or_404(
        base.select_related('author', 'category').prefetch_related('tags'),
        slug=slug,
    )


def home(request):
    """Public homepage with hero featured post, paginated grid, and sidebar."""
    published = Post.objects.published().with_card_data()
    featured_post = published.first()
    # Exclude the featured post from the grid so it isn't shown twice on the homepage.
    grid_posts = published.exclude(pk=featured_post.pk) if featured_post else published
    page_obj = paginate(request, grid_posts)

    context = {
        'featured_post': featured_post,
        'page_obj': page_obj,
    }
    return render(request, 'blog/home.html', context)


def post_detail(request, slug):
    """Display a single article, approved comments, and comment form."""
    post = get_public_or_staff_post(request, slug)
    return render(request, 'blog/post_detail.html', post_detail_context(post))


@require_POST
def add_comment(request, slug):
    """Handle comment form submission; comments await moderator approval."""
    post = get_public_or_staff_post(request, slug)
    form = CommentForm(request.POST)
    if form.is_valid():
        comment = form.save(commit=False)
        comment.post = post
        comment.is_approved = False
        comment.save()
        messages.success(
            request,
            'Thank you for joining the conversation! Your comment is awaiting approval and will appear once reviewed.',
        )
        return redirect(f'{post.get_absolute_url()}#comments')

    # Re-render the detail page with validation messages preserved.
    context = post_detail_context(post, form=form)
    return render(request, 'blog/post_detail.html', context, status=400)


def category_list(request):
    """Show all categories as rich topic cards with recent headlines."""
    categories = Category.objects.annotate(
        post_count=Count('posts', filter=Q(posts__is_published=True), distinct=True)
    ).prefetch_related('posts').order_by('-post_count', 'name')

    category_cards = []
    for cat in categories:
        published_posts = [p for p in cat.posts.all() if p.is_published][:3]
        category_cards.append({'category': cat, 'recent_posts': published_posts})

    return render(
        request,
        'blog/categories.html',
        {'category_cards': category_cards},
    )


def category_detail(request, slug):
    """Filter published posts belonging to a specific category."""
    category = get_object_or_404(Category, slug=slug)
    posts = Post.objects.published().filter(category=category).with_card_data()
    page_obj = paginate(request, posts)
    return render(
        request,
        'blog/post_list.html',
        {
            'list_kind': 'category',
            'active_category': category,
            'page_obj': page_obj,
            'total_results': page_obj.paginator.count,
        },
    )


def tag_detail(request, slug):
    """Filter published posts carrying a specific tag."""
    tag = get_object_or_404(Tag, slug=slug)
    posts = Post.objects.published().filter(tags=tag).with_card_data()
    page_obj = paginate(request, posts)
    return render(
        request,
        'blog/post_list.html',
        {
            'list_kind': 'tag',
            'active_tag': tag,
            'page_obj': page_obj,
            'total_results': page_obj.paginator.count,
        },
    )


def search(request):
    """Search published posts by title, excerpt, or body content."""
    query = request.GET.get('q', '').strip()
    posts = Post.objects.published().with_card_data()
    if query:
        posts = posts.filter(
            Q(title__icontains=query)
            | Q(excerpt__icontains=query)
            | Q(content__icontains=query)
        ).distinct().order_by('-created_at', '-pk')

    page_obj = paginate(request, posts)
    return render(
        request,
        'blog/post_list.html',
        {
            'list_kind': 'search',
            'search_query': query,
            'page_obj': page_obj,
            'total_results': page_obj.paginator.count,
        },
    )


def about(request):
    """Editorial about page with live journal numbers."""
    stats = {
        'posts': Post.objects.filter(is_published=True).count(),
        'categories': Category.objects.count(),
        'comments': Comment.objects.filter(is_approved=True).count(),
        'authors': Post.objects.values('author').distinct().count(),
    }
    return render(request, 'blog/about.html', {'about_stats': stats})


@staff_member_required
def dashboard(request):
    """
    Staff-only custom dashboard at /dashboard/.

    Provides stats cards, quick actions, recent posts/comments, and one-click
    moderation (approve/unapprove comments, publish/unpublish posts).
    """
    if request.method == 'POST':
        action = request.POST.get('action')
        if action in ('approve_comment', 'toggle_comment'):
            comment = get_object_or_404(Comment, pk=request.POST.get('item_id'))
            if action == 'approve_comment':
                comment.is_approved = True
            else:
                comment.is_approved = not comment.is_approved
            comment.save(update_fields=['is_approved'])
            messages.success(
                request,
                f'Comment by {comment.name} {"approved" if comment.is_approved else "moved to pending"}.',
            )
        elif action == 'toggle_post':
            post = get_object_or_404(Post, pk=request.POST.get('item_id'))
            post.is_published = not post.is_published
            post.save(update_fields=['is_published', 'updated_at'])
            messages.success(
                request,
                f'"{post.title}" is now {"published" if post.is_published else "a draft"}.',
            )
        return redirect(reverse('blog:dashboard'))

    stats = get_blog_stats()
    max_cat_posts = max(
        [cat.published_count for cat in stats['categories_breakdown']] or [1]
    ) or 1

    context = {
        **stats,
        'max_cat_posts': max_cat_posts,
    }
    return render(request, 'dashboard/dashboard.html', context)
