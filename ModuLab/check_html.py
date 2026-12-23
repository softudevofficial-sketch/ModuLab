import os
import django
import re
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'myshop.settings')
django.setup()
from django.test import Client
from django.contrib.auth import get_user_model
User = get_user_model()
user = User.objects.filter(is_staff=True).first()
c = Client(SERVER_NAME='127.0.0.1')
c.force_login(user)
r = c.get('/admin-dashboard/')
html = r.content.decode('utf-8')
print('VAPID in HTML:', 'django-webpush-vapid-key' in html)
if 'django-webpush-vapid-key' in html:
    match = re.search(r'<meta name="django-webpush-vapid-key" content="([^"]*)">', html)
    print('Key:', match.group(1) if match else 'No match')
