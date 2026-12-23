import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'myshop.settings')
django.setup()

from django.contrib.sites.models import Site
from allauth.socialaccount.models import SocialApp

try:
    current_site = Site.objects.get(id=1)
    print(f"Current Site (ID=1): {current_site.domain} - {current_site.name}")
except Site.DoesNotExist:
    print("Site with ID=1 does not exist.")

apps = SocialApp.objects.filter(provider='google')
if apps.exists():
    for app in apps:
        print(f"SocialApp found: {app.name} (Provider: {app.provider})")
        print(f"  Client ID: {app.client_id}")
        sites = app.sites.all()
        print(f"  Attached to sites: {[s.id for s in sites]}")
        if not sites.filter(id=1).exists():
             print("  WARNING: Not attached to Site ID 1")
else:
    print("No SocialApp found for provider 'google'.")
