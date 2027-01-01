"""
Blog data models: Category, Tag, Post, and Comment.
"""
import math

from django.conf import settings
from django.db import models
from django.db.models import Count, Q
from django.urls import reverse
from django.utils.text import slugify


def unique_slug(instance, value, slug_field='slug'):
    """Generate a URL-safe, model-unique slug from a source string."""
    base = slugify(value)[:230] or 'item'
    slug = base
    model = instance.__class__
    counter = 2
    qs = model.objects.filter(**{slug_field: slug})
    if instance.pk:
        qs = qs.exclude(pk=instance.pk)
    while qs.exists():
        slug = f'{base}-{counter}'
        qs = model.objects.filter(**{slug_field: slug})
        if instance.pk:
            qs = qs.exclude(pk=instance.pk)
        counter += 1
    return slug


class Category(models.Model):
    """A broad topic grouping for posts (e.g. Design, Web Development)."""

    name = models.CharField(max_length=100, unique=True)
    slug = models.SlugField(max_length=120, unique=True, blank=True)

    class Meta:
        ordering = ['name']
        verbose_name = 'Category'
        verbose_name_plural = 'Categories'

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('blog:category_detail', kwargs={'slug': self.slug})

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(self, self.name)
        super().save(*args, **kwargs)


class Tag(models.Model):
    """A granular keyword label that can be attached to many posts."""

    name = models.CharField(max_length=50, unique=True)
    slug = models.SlugField(max_length=60, unique=True, blank=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return self.name

    def get_absolute_url(self):
        return reverse('blog:tag_detail', kwargs={'slug': self.slug})

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(self, self.name)
        super().save(*args, **kwargs)


class PostQuerySet(models.QuerySet):
    """Reusable query helpers for Post."""

    def published(self):
        """Only posts visible to public readers, ordered newest first."""
        return self.filter(is_published=True).order_by('-created_at', '-pk')

    def with_card_data(self):
        """Eager-load related objects and annotate approved comment counts."""
        return (
            self.select_related('author', 'category')
            .prefetch_related('tags')
            .annotate(
                approved_comments_count=Count(
                    'comments',
                    filter=Q(comments__is_approved=True),
                    distinct=True,
                )
            )
        )


class Post(models.Model):
    """A blog article with rich metadata, tags, and cover art."""

    title = models.CharField(max_length=220)
    slug = models.SlugField(max_length=250, unique=True, blank=True)
    author = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='posts',
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        related_name='posts',
    )
    tags = models.ManyToManyField(Tag, related_name='posts', blank=True)
    excerpt = models.TextField(max_length=320, blank=True)
    content = models.TextField()
    cover_image = models.ImageField(upload_to='covers/', blank=True, null=True)
    is_published = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    objects = PostQuerySet.as_manager()

    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['-created_at'], name='blog_post_created_idx'),
            models.Index(fields=['is_published', '-created_at'], name='blog_post_pub_created_idx'),
        ]

    def __str__(self):
        return self.title

    def get_absolute_url(self):
        return reverse('blog:post_detail', kwargs={'slug': self.slug})

    @property
    def read_time(self):
        """Estimated reading time in minutes (~200 words per minute)."""
        words = len(self.content.split())
        return max(1, math.ceil(words / 200))

    @property
    def display_author(self):
        """Human-friendly author name."""
        full_name = self.author.get_full_name().strip()
        return full_name or self.author.username

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = unique_slug(self, self.title)
        if not self.excerpt:
            plain = ' '.join(self.content.split())
            self.excerpt = (plain[:297] + '...') if len(plain) > 300 else plain
        super().save(*args, **kwargs)


class Comment(models.Model):
    """A reader comment. Only approved comments appear on public pages."""

    post = models.ForeignKey(
        Post,
        on_delete=models.CASCADE,
        related_name='comments',
    )
    name = models.CharField(max_length=80)
    email = models.EmailField()
    body = models.TextField(max_length=2000)
    is_approved = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at']
        indexes = [
            models.Index(fields=['is_approved', '-created_at'], name='blog_comment_mod_idx'),
        ]

    def __str__(self):
        return f'Comment by {self.name} on "{self.post.title[:40]}"'
