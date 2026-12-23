import os
import django
import traceback

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'myshop.settings')
django.setup()

from django.test import Client
from django.contrib.auth import get_user_model

try:
    User = get_user_model()
    user = User.objects.filter(is_staff=True).first()
    if not user:
        user = User.objects.create_superuser('admin_test', 'admin@test.com', 'password')
    c = Client(SERVER_NAME='127.0.0.1')
    c.force_login(user)
    
    print("Fetching /admin-dashboard/ ...")
    response = c.get('/admin-dashboard/')
    print("STATUS CODE:", response.status_code)
    with open('response2.html', 'w', encoding='utf-8') as f:
        f.write(response.content.decode('utf-8'))
    print("Wrote response2.html")
except Exception as e:
    traceback.print_exc()
