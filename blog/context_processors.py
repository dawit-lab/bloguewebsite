"""
Template context processors providing shared blog navigation data.
"""
from django.db.models import Count, Q

from .models import Category, Comment, Post, Tag


def blog_globals(request):
    """Categories with counts, popular tags, and journal stats for all pages."""
    return {
        'nav_categories': Category.objects.annotate(
            published_count=Count(
                'posts', filter=Q(posts__is_published=True), distinct=True
            )
        ).order_by('name'),
        'nav_tags': Tag.objects.annotate(
            published_count=Count(
                'posts', filter=Q(posts__is_published=True), distinct=True
            )
        )
        .filter(published_count__gt=0)
        .order_by('name')[:24],
        'journal_stats': {
            'posts': Post.objects.filter(is_published=True).count(),
            'categories': Category.objects.count(),
            'comments': Comment.objects.filter(is_approved=True).count(),
        },
    }
