"""
Unit and integration tests for Inkwell models, public views, admin, and dashboard.
"""
from django.contrib.auth.models import User
from django.test import Client, TestCase
from django.urls import reverse

from .forms import CommentForm
from .models import Category, Comment, Post, Tag
from .templatetags.blog_extras import render_body


class InkwellTestMixin:
    """Shared fixtures for blog tests."""

    def setUp(self):
        super().setUp()
        self.author = User.objects.create_user(
            username='author',
            password='pass12345',
            first_name='Maya',
            last_name='Lin',
        )
        self.staff = User.objects.create_user(
            username='editor',
            password='pass12345',
            is_staff=True,
            is_superuser=True,
        )
        self.category = Category.objects.create(name='Design')
        self.tag = Tag.objects.create(name='Typography')
        self.posts = []
        for i in range(8):
            p = Post.objects.create(
                title=f'Editorial Story {i + 1}',
                author=self.author,
                category=self.category,
                content=('word ' * (200 * (i + 1) - 1)) + f'uniquephrase{i}',
                is_published=(i < 6),
            )
            p.tags.add(self.tag)
            self.posts.append(p)
        self.approved_comment = Comment.objects.create(
            post=self.posts[0],
            name='Reader One',
            email='reader1@example.com',
            body='A thoughtful and approved comment.',
            is_approved=True,
        )
        self.pending_comment = Comment.objects.create(
            post=self.posts[0],
            name='Pending Reader',
            email='pending@example.com',
            body='This comment awaits moderation.',
            is_approved=False,
        )


class ModelTests(InkwellTestMixin, TestCase):
    def test_category_and_tag_slugs_auto_generated_and_unique(self):
        self.assertEqual(self.category.slug, 'design')
        self.assertEqual(self.tag.slug, 'typography')
        # Post titles are not unique; duplicate titles get distinct slugs.
        p1 = Post.objects.create(title='Same Title', author=self.author, category=self.category, content='Body.')
        p2 = Post.objects.create(title='Same Title', author=self.author, category=self.category, content='Body.')
        self.assertEqual(p1.slug, 'same-title')
        self.assertEqual(p2.slug, 'same-title-2')

    def test_post_slug_and_excerpt_autofill(self):
        post = Post.objects.create(
            title='Hello World Post',
            author=self.author,
            category=self.category,
            content='Short body.',
        )
        self.assertEqual(post.slug, 'hello-world-post')
        self.assertEqual(post.excerpt, 'Short body.')
        self.assertEqual(post.get_absolute_url(), f'/post/{post.slug}/')

    def test_post_read_time_and_display_author(self):
        self.assertEqual(self.posts[0].read_time, 1)
        self.assertEqual(self.posts[1].read_time, 2)
        self.assertEqual(self.posts[0].display_author, 'Maya Lin')

    def test_published_queryset_and_approved_comment_annotation(self):
        published = Post.objects.published()
        self.assertEqual(published.count(), 6)
        annotated = published.with_card_data().get(pk=self.posts[0].pk)
        self.assertEqual(annotated.approved_comments_count, 1)

    def test_render_body_escapes_html_and_formats_blocks(self):
        html = render_body('## Heading\n\n<script>alert(1)</script>\n\n> Quote line\n\n- Item one')
        self.assertIn('<h2>', html)
        self.assertNotIn('<script>', html)
        self.assertIn('&lt;script&gt;', html)
        self.assertIn('<blockquote>', html)
        self.assertIn('<ul>', html)


class PublicViewsTests(InkwellTestMixin, TestCase):
    def test_homepage_renders_published_only_and_paginates(self):
        response = self.client.get(reverse('blog:home'))
        self.assertEqual(response.status_code, 200)
        # Featured post is shown in the hero and excluded from the grid to avoid duplication.
        featured = response.context['featured_post']
        self.assertIsNotNone(featured)
        page_titles = [p.title for p in response.context['page_obj'].object_list]
        self.assertNotIn(featured.title, page_titles)
        self.assertEqual(len(response.context['page_obj']), 5)
        self.assertFalse(response.context['page_obj'].has_next())
        # Draft post title should not appear in the public grid.
        self.assertNotIn(self.posts[7].title, page_titles)
        # Non-featured published post is present in the grid.
        self.assertContains(response, self.posts[1].title)

    def test_post_detail_shows_only_approved_comments(self):
        response = self.client.get(self.posts[0].get_absolute_url())
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'A thoughtful and approved comment.')
        self.assertNotContains(response, 'This comment awaits moderation.')
        self.assertEqual(response.context['comment_count'], 1)

    def test_draft_post_visibility_for_public_vs_staff(self):
        draft_url = self.posts[7].get_absolute_url()
        self.assertEqual(self.client.get(draft_url).status_code, 404)
        self.client.force_login(self.staff)
        self.assertEqual(self.client.get(draft_url).status_code, 200)

    def test_comment_submission_requires_post_and_moderates(self):
        url = reverse('blog:add_comment', kwargs={'slug': self.posts[0].slug})
        self.assertEqual(self.client.get(url).status_code, 405)

        response = self.client.post(
            url,
            {'name': 'New Fan', 'email': 'fan@example.com', 'body': '<b>Loved</b> this piece!'},
        )
        self.assertEqual(response.status_code, 302)
        comment = Comment.objects.latest('created_at')
        self.assertFalse(comment.is_approved)
        self.assertEqual(comment.post, self.posts[0])

        # Not visible publicly until approved
        detail = self.client.get(self.posts[0].get_absolute_url())
        self.assertNotContains(detail, 'Loved</b> this piece!')

    def test_comment_form_validation_errors(self):
        form = CommentForm(data={'name': 'A', 'email': 'not-an-email', 'body': 'hi'})
        self.assertFalse(form.is_valid())
        self.assertIn('email', form.errors)
        self.assertIn('body', form.errors)

        response = self.client.post(
            reverse('blog:add_comment', kwargs={'slug': self.posts[0].slug}),
            {'name': '', 'email': 'bad', 'body': ''},
        )
        self.assertEqual(response.status_code, 400)

    def test_category_tag_search_and_about_pages(self):
        r_cat = self.client.get(reverse('blog:category_list'))
        self.assertEqual(r_cat.status_code, 200)

        r_cat_detail = self.client.get(self.category.get_absolute_url())
        self.assertEqual(r_cat_detail.status_code, 200)
        self.assertEqual(r_cat_detail.context['total_results'], 6)

        r_tag = self.client.get(self.tag.get_absolute_url())
        self.assertEqual(r_tag.status_code, 200)
        self.assertEqual(r_tag.context['total_results'], 6)

        r_search = self.client.get(reverse('blog:search'), {'q': 'uniquephrase3'})
        self.assertEqual(r_search.status_code, 200)
        self.assertEqual(r_search.context['total_results'], 1)

        # Draft body also contains uniquephrase7, must NOT appear in public search
        r_draft_search = self.client.get(reverse('blog:search'), {'q': 'uniquephrase7'})
        self.assertEqual(r_draft_search.context['total_results'], 0)

        r_about = self.client.get(reverse('blog:about'))
        self.assertEqual(r_about.status_code, 200)

        self.assertEqual(self.client.get(reverse('blog:tag_detail', kwargs={'slug': 'missing'})).status_code, 404)
        self.assertEqual(self.client.get(reverse('blog:category_detail', kwargs={'slug': 'missing'})).status_code, 404)


class AdminAndDashboardTests(InkwellTestMixin, TestCase):
    def test_admin_login_page_custom_branding(self):
        response = self.client.get(reverse('admin:login'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'ink-login-card')
        self.assertContains(response, 'admin_custom.css')

    def test_admin_pages_require_staff_and_render_for_admin(self):
        self.assertEqual(self.client.get(reverse('admin:index')).status_code, 302)
        self.client.force_login(self.staff)

        urls = [
            reverse('admin:index'),
            reverse('admin:blog_post_changelist'),
            reverse('admin:blog_post_add'),
            reverse('admin:blog_post_change', args=[self.posts[0].pk]),
            reverse('admin:blog_comment_changelist'),
            reverse('admin:blog_category_changelist'),
            reverse('admin:blog_tag_changelist'),
            reverse('admin:auth_user_changelist'),
            reverse('admin:auth_group_changelist'),
        ]
        for url in urls:
            with self.subTest(url=url):
                response = self.client.get(url)
                self.assertEqual(response.status_code, 200)
                self.assertContains(response, 'admin_custom.css')

        idx = self.client.get(reverse('admin:index'))
        self.assertIn('stats', idx.context)
        self.assertEqual(idx.context['stats']['total_posts'], 8)
        self.assertEqual(idx.context['pending_comments_count'], 1)

    def test_dashboard_access_control(self):
        url = reverse('blog:dashboard')
        # Anonymous redirected to login
        response = self.client.get(url)
        self.assertEqual(response.status_code, 302)
        self.assertIn('/admin/login/', response.url)

        # Non-staff user redirected to login as well
        self.client.force_login(self.author)
        self.assertEqual(self.client.get(url).status_code, 302)

        # Staff gets dashboard
        self.client.force_login(self.staff)
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['total_posts'], 8)
        self.assertEqual(response.context['pending_comments'], 1)

    def test_dashboard_moderation_actions(self):
        self.client.force_login(self.staff)
        url = reverse('blog:dashboard')

        self.client.post(url, {'action': 'approve_comment', 'item_id': self.pending_comment.pk})
        self.pending_comment.refresh_from_db()
        self.assertTrue(self.pending_comment.is_approved)

        self.client.post(url, {'action': 'toggle_comment', 'item_id': self.approved_comment.pk})
        self.approved_comment.refresh_from_db()
        self.assertFalse(self.approved_comment.is_approved)

        draft = self.posts[7]
        self.client.post(url, {'action': 'toggle_post', 'item_id': draft.pk})
        draft.refresh_from_db()
        self.assertTrue(draft.is_published)

    def test_logout_via_post(self):
        self.client.force_login(self.staff)
        response = self.client.post(reverse('admin:logout'))
        self.assertEqual(response.status_code, 200)
