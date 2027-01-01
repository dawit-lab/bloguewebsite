"""
URL configuration for bloguewebsite project.
"""
from django.conf import settings
from django.conf.urls.static import static
from django.urls import include, path
from django.urls import re_path
from django.views.static import serve

from blog.admin import admin_site

urlpatterns = [
    # Modernized Django admin (mounted with our custom AdminSite subclass)
    path('admin/', admin_site.urls),
    # Public blog, auth-protected studio dashboard, and blog URLs
    path('', include('blog.urls')),
    re_path(r"^media/(?P<path>.*)$", serve, {"document_root": settings.MEDIA_ROOT}),
]

# Serve user-uploaded media files during development
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
