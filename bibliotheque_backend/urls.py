from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path("admin/", admin.site.urls),
    path("accounts/", include(("apps.accounts.urls", "accounts"), namespace="accounts")),
    path("accounts/", include("allauth.urls")),
    path("", include(("apps.accounts.me_urls", "me"), namespace="me")),
    path("catalog/", include(("apps.catalog.urls", "catalog"), namespace="catalog")),
    path("staff/", include(("apps.dashboard.urls", "dashboard"), namespace="dashboard")),
    path("__reload__/", include("django_browser_reload.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
