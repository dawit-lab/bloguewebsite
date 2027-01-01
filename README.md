# Inkwell — Django Blog & Editorial Studio

Inkwell is a complete, modern blog application built with **Django 6 + SQLite** (also compatible with Django 5.2+). It pairs an editorial public magazine ("Paper & Terracotta" design system) with a fully reskinned Django admin and a dedicated staff-only **Studio Dashboard** at `/dashboard/`.

## Highlights

- **Public journal (`/`)**
  - Sticky glassmorphic navbar with logo, Home, Categories dropdown, About, live search box, and **light/dark theme toggle** (persisted in `localStorage`).
  - Hero section with a featured story, responsive post cards (cover art, category badge, tags, excerpt, author, date, read time), topic/tag sidebar, and clean pagination (6 posts/page).
  - Post detail pages with reading-progress bar, safe lightweight markup rendering (headings `##`, quotes `>`, lists `-`, paragraphs), tags, related stories, approved comments list, and a moderated comment form.
  - Category directory (`/categories/`), category archives (`/category/<slug>/`), tag archives (`/tag/<slug>/`), search (`/search/?q=...`), and an About page (`/about/`).
- **Custom Django Admin (`/admin/`)**
  - Built on a custom `AdminSite` subclass (`blog.admin.admin_site`) with custom `base_site.html`, `index.html`, and `login.html` templates plus `static/css/admin_custom.css` and `static/js/admin_custom.js`.
  - Custom split-panel login screen, editorial dashboard home (hero banner, stat cards, recent posts/comments, quick management panel, admin activity log), dark sidebar with workspace quick links, styled tables, filters, forms, buttons, and native dark-mode support.
  - Bulk actions (publish/unpublish posts, approve/pend comments), inline `list_editable` flags, filters, search, date hierarchy, tag filter-horizontal widget, and cover image previews.
- **Studio Dashboard (`/dashboard/`)**
  - Staff-only (`@staff_member_required`, non-staff users redirected to admin login).
  - Stats cards (total, published, and draft posts; pending and approved comments; categories), quick action buttons, recent posts & comments tables, category distribution bars, and an approval queue.
  - One-click POST moderation to approve/unapprove comments and publish/unpublish posts directly from the page.
- **Seeding & cover generation**
  - `python manage.py seed_blog` creates a superuser (`admin` / `admin12345` by default), a secondary author, 6 categories, 17 tags, 8 full-length realistic essays, 15 comments (12 approved, 3 pending), and generates 8 geometric cover JPEGs locally with **Pillow** (no network needed).
  - Safe to re-run (idempotent `get_or_create` / `update_or_create` by slug/name; also resets the superuser password to the given/default value).

## Project Structure

```
bloguewebsite/
├── manage.py
├── requirements.txt
├── db.sqlite3                      # Pre-migrated & pre-seeded SQLite database
├── bloguewebsite/
│   ├── settings.py                 # Apps, templates, context processors, static/media
│   ├── urls.py                     # Mounts admin_site at /admin/, blog.urls at /
│   └── wsgi.py / asgi.py
├── blog/
│   ├── models.py                   # Category, Tag, Post, Comment + query helpers
│   ├── admin.py                    # InkwellAdminSite & ModelAdmin configs
│   ├── forms.py                    # CommentForm ModelForm
│   ├── views.py                    # Public views, add_comment, staff dashboard
│   ├── urls.py                     # Namespaced blog URLs (app_name = 'blog')
│   ├── context_processors.py       # Global nav categories/tags & journal stats
│   ├── stats.py                    # Shared dashboard statistics queries
│   ├── tests.py                    # 16 model/view/admin/dashboard tests
│   ├── templatetags/blog_extras.py # SVG icon tag, render_body, colors, pagination helpers
│   ├── migrations/0001_initial.py
│   └── management/commands/seed_blog.py
├── templates/
│   ├── base.html                   # Public layout (nav, footer, theme script)
│   ├── blog/                       # home, post_detail, post_list, categories, about
│   ├── partials/                   # _post_card, _sidebar, _pagination
│   ├── dashboard/dashboard.html    # Studio dashboard template
│   └── admin/                      # base_site.html, index.html, login.html
├── static/
│   ├── css/                        # style.css, dashboard.css, admin_custom.css
│   └── js/                         # main.js, admin_custom.js
└── media/covers/                   # Generated cover artwork JPEGs
```

## Setup & Run (exact terminal commands)

The project includes a ready-to-use SQLite database (`db.sqlite3`) that is already migrated and seeded. To run it immediately:

```bash
cd /Users/a1/django/bloguewebsite
source /Users/a1/django/venv/bin/activate
python manage.py runserver
```

### From a fresh environment / fresh database

If setting up on another machine (or after deleting `db.sqlite3` and `media/covers/`), run:

```bash
cd /Users/a1/django/bloguewebsite

# 1. Create and activate a virtual environment
python3 -m venv venv
source venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Apply database migrations (SQLite)
python manage.py makemigrations blog
python manage.py migrate

# 4. Seed superuser, sample data, and cover images
python manage.py seed_blog

# 5. Start the development server
python manage.py runserver
```

Optional custom superuser credentials during seeding:

```bash
python manage.py seed_blog --superuser-username admin --superuser-email you@example.com --superuser-password YourPass123
```

Optional production static collection:

```bash
python manage.py collectstatic --noinput
```

## URLs & Default Credentials

| Page | URL | Access |
|---|---|---|
| Homepage | http://127.0.0.1:8000/ | Public |
| Categories | http://127.0.0.1:8000/categories/ | Public |
| Search | http://127.0.0.1:8000/search/?q=Django | Public |
| About | http://127.0.0.1:8000/about/ | Public |
| Studio Dashboard | http://127.0.0.1:8000/dashboard/ | Staff only |
| Custom Admin | http://127.0.0.1:8000/admin/ | Staff only |

- **Superuser username:** `admin`
- **Superuser password:** `admin12345`

Staff logins redirect to `/dashboard/` by default when no `next` URL is supplied (`LOGIN_REDIRECT_URL`).

## Running Tests

```bash
cd /Users/a1/django/bloguewebsite
source /Users/a1/django/venv/bin/activate
python manage.py test
```
# bloguewebsite
