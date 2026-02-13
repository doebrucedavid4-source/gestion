from __future__ import annotations

from django.contrib.sites.models import Site
from allauth.socialaccount.models import SocialApp

from .models import Notification


def notifications_unread_count(request):
    if not request.user.is_authenticated:
        return {"notifications_unread_count": 0}
    count = Notification.objects.filter(user=request.user, is_read=False).count()
    return {"notifications_unread_count": count}


def social_providers(request):
    try:
        site = Site.objects.get_current()
        apps = SocialApp.objects.filter(sites=site).values_list("provider", flat=True)
        providers = set(apps)
    except Exception:
        providers = set()
    return {"social_providers": providers}
