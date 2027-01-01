"""
Modernized Django admin configuration.

Uses a dedicated AdminSite instance (namespace "admin") so the admin home
and global context include live blog statistics alongside custom templates.
"""
from django.contrib import admin
from django.contrib.auth.admin import GroupAdmin, UserAdmin
from django.contrib.auth.models import Group, User
from django.db.models import Count
from django.utils.html import format_html

from .models import Category, Comment, Post, Tag
from .stats import get_blog_stats


class InkwellAdminSite(admin.AdminSite):
    """Custom AdminSite powering /admin/ with Inkwell branding and stats."""

    site_header = 'Inkwell Studio'
    site_title = 'Inkwell Admin'
    index_title = 'Studio Overview'
    site_url = '/'

    def each_context(self, request):
        context = super().each_context(request)
        try:
            context['pending_comments_count'] = Comment.objects.filter(
                is_approved=False
            ).count()
            context['published_posts_count'] = Post.objects.filter(
                is_published=True
            ).count()
        except Exception:
            # Keeps login / error pages working even before initial migration.
            context['pending_comments_count'] = 0
            context['published_posts_count'] = 0
        return context

    def index(self, request, extra_context=None):
        extra_context = extra_context or {}
        try:
            extra_context['stats'] = get_blog_stats()
        except Exception:
            extra_context['stats'] = None
        return super().index(request, extra_context)


admin_site = InkwellAdminSite(name='admin')


@admin.display(description='Published posts')
def category_post_count(obj):
    return getattr(obj, 'published_count', obj.posts.filter(is_published=True).count())


@admin.display(description='Posts')
def tag_post_count(obj):
    return getattr(obj, 'post_count', obj.posts.count())


class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', category_post_count)
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ('name',)
    ordering = ('name',)

    def get_queryset(self, request):
        from django.db.models import Q

        qs = super().get_queryset(request)
        return qs.annotate(
            published_count=Count(
                'posts', filter=Q(posts__is_published=True), distinct=True
            )
        )


class TagAdmin(admin.ModelAdmin):
    list_display = ('name', 'slug', tag_post_count)
    prepopulated_fields = {'slug': ('name',)}
    search_fields = ('name',)
    ordering = ('name',)

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.annotate(post_count=Count('posts', distinct=True))


class PostAdmin(admin.ModelAdmin):
    list_display = (
        'title',
        'category',
        'author',
        'is_published',
        'comment_total',
        'created_at',
    )
    list_display_links = ('title',)
    list_editable = ('is_published',)
    list_filter = ('is_published', 'category', 'tags', 'created_at')
    search_fields = (
        'title',
        'excerpt',
        'content',
        'author__username',
        'author__first_name',
        'author__last_name',
    )
    prepopulated_fields = {'slug': ('title',)}
    filter_horizontal = ('tags',)
    date_hierarchy = 'created_at'
    readonly_fields = ('created_at', 'updated_at', 'cover_preview')
    fieldsets = (
        (
            'Story',
            {
                'description': 'Write your headline, a short summary for cards, and the full article body.',
                'fields': ('title', 'slug', 'excerpt', 'content'),
            },
        ),
        (
            'Organization & visibility',
            {
                'fields': ('author', 'category', 'tags', 'is_published'),
            },
        ),
        (
            'Cover artwork',
            {
                'fields': ('cover_image', 'cover_preview'),
            },
        ),
        (
            'Timestamps',
            {
                'classes': ('collapse',),
                'fields': ('created_at', 'updated_at'),
            },
        ),
    )

    def get_queryset(self, request):
        qs = super().get_queryset(request)
        return qs.annotate(_comment_total=Count('comments', distinct=True))

    @admin.display(description='Comments', ordering='_comment_total')
    def comment_total(self, obj):
        return getattr(obj, '_comment_total', obj.comments.count())

    @admin.display(description='Cover preview')
    def cover_preview(self, obj):
        if obj and obj.cover_image:
            return format_html(
                '<img src="{}" alt="" style="max-width:320px;max-height:200px;'
                'border-radius:12px;object-fit:cover;box-shadow:0 6px 20px rgba(0,0,0,.12);" />',
                obj.cover_image.url,
            )
        return format_html('<span style="color:#888;">{}</span>', 'No cover image uploaded yet.')

    @admin.action(description='Publish selected posts')
    def publish_posts(self, request, queryset):
        updated = queryset.update(is_published=True)
        self.message_user(request, f'{updated} post(s) published.')

    @admin.action(description='Unpublish (revert to draft) selected posts')
    def unpublish_posts(self, request, queryset):
        updated = queryset.update(is_published=False)
        self.message_user(request, f'{updated} post(s) moved to drafts.')

    actions = ['publish_posts', 'unpublish_posts']


class CommentAdmin(admin.ModelAdmin):
    list_display = ('body_preview', 'name', 'post', 'is_approved', 'created_at')
    list_display_links = ('body_preview',)
    list_editable = ('is_approved',)
    list_filter = ('is_approved', 'created_at')
    search_fields = ('name', 'email', 'body', 'post__title')
    readonly_fields = ('created_at',)
    ordering = ('-created_at',)

    @admin.display(description='Comment')
    def body_preview(self, obj):
        text = obj.body
        return text if len(text) <= 70 else f'{text[:67]}...'

    @admin.action(description='Approve selected comments')
    def approve_comments(self, request, queryset):
        updated = queryset.update(is_approved=True)
        self.message_user(request, f'{updated} comment(s) approved.')

    @admin.action(description='Mark selected comments as pending')
    def unapprove_comments(self, request, queryset):
        updated = queryset.update(is_approved=False)
        self.message_user(request, f'{updated} comment(s) moved to pending.')

    actions = ['approve_comments', 'unapprove_comments']


# Register models on our custom admin site.
admin_site.register(Post, PostAdmin)
admin_site.register(Category, CategoryAdmin)
admin_site.register(Tag, TagAdmin)
admin_site.register(Comment, CommentAdmin)
admin_site.register(User, UserAdmin)
admin_site.register(Group, GroupAdmin)
