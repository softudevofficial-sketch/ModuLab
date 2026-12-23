"""
WSGI config for myshop project.

It exposes the WSGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/4.2/howto/deployment/wsgi/
"""

import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ModuLab.settings')

application = get_wsgi_application()

# Inicializacion automatica en Render (Google OAuth y Superusuario)
try:
    from init_render import init
    init()
except Exception as e:
    print("Nota sobre init_render:", e)
