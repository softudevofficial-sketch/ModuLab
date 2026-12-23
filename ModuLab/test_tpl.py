import os
import django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'myshop.settings')
django.setup()
from django.template import Context, Template
from django.contrib.auth import get_user_model
User = get_user_model()
user = User.objects.filter(is_staff=True).first()
t = Template('{% if user.is_authenticated or group %}<meta name="django-webpush-vapid-key" content="{{ vapid_public_key }}">{% endif %}')
print('Render:', t.render(Context({'user': user, 'vapid_public_key': 'KEY123'})))
