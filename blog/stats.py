"""
Shared statistics queries for the custom dashboard and the admin home page.
"""
from django.db.models import Count, Q

from .models import Category, Comment, Post, Tag


def get_blog_stats():
    """Return aggregate counters, recent activity, and category breakdowns."""
    total_posts = Post.objects.count()
    published_posts = Post.objects.filter(is_published=True).count()
    draft_posts = total_posts - published_posts
    pending_comments = Comment.objects.filter(is_approved=False).count()
    approved_comments = Comment.objects.filter(is_approved=True).count()
    total_comments = pending_comments + approved_comments

    recent_posts = (
        Post.objects.select_related('author', 'category')
        .annotate(
            approved_comments_count=Count(
                'comments',
                filter=Q(comments__is_approved=True),
                distinct=True,
            )
        )
        .order_by('-created_at')[:6]
    )

    recent_comments = (
        Comment.objects.select_related('post')
        .order_by('-created_at')[:8]
    )

    pending_comments_list = (
        Comment.objects.filter(is_approved=False)
        .select_related('post')
        .order_by('-created_at')[:5]
    )

    categories = (
        Category.objects.annotate(
            published_count=Count(
                'posts', filter=Q(posts__is_published=True), distinct=True
            )
        )
        .order_by('-published_count', 'name')
    )

    return {
        'total_posts': total_posts,
        'published_posts': published_posts,
        'draft_posts': draft_posts,
        'pending_comments': pending_comments,
        'approved_comments': approved_comments,
        'total_comments': total_comments,
        'categories_count': Category.objects.count(),
        'tags_count': Tag.objects.count(),
        'recent_posts': recent_posts,
        'recent_comments': recent_comments,
        'pending_comments_list': pending_comments_list,
        'categories_breakdown': categories,
    }
