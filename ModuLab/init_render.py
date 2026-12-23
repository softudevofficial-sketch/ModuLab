import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'ModuLab.settings')
django.setup()

from django.contrib.sites.models import Site
try:
    from allauth.socialaccount.models import SocialApp
except Exception:
    SocialApp = None
from django.contrib.auth.models import User

def init():
    # 1. Configurar o actualizar el Sitio actual (SITE_ID = 1)
    domain = os.environ.get('RENDER_EXTERNAL_HOSTNAME', 'myshop-wgdz.onrender.com')
    site, _ = Site.objects.get_or_create(id=1, defaults={'domain': domain, 'name': 'MyShop'})
    site.domain = domain
    site.name = 'MyShop'
    site.save()
    print(f"Sitio ID=1 actualizado con dominio: {domain}")

    # 2. Evitar MultipleObjectsReturned: eliminar registros duplicados en BD
    # (Allauth ya obtiene la configuracion unica directamente de settings.py)
    if SocialApp is not None:
        SocialApp.objects.filter(provider='google').delete()

    # 4. Usuario administrador: la contrasena se toma de la variable de entorno
    #    ADMIN_PASSWORD (nunca se escribe en el codigo).
    admin_user, created = User.objects.get_or_create(
        username='admin',
        defaults={
            'email': 'admin@mail.com',
            'is_staff': True,
            'is_superuser': True,
            'is_active': True,
        }
    )
    admin_password = os.environ.get('ADMIN_PASSWORD', '')
    if admin_password:
        admin_user.set_password(admin_password)
        print("Contrasena de administrador 'admin' actualizada desde ADMIN_PASSWORD")
    elif created:
        import secrets
        generated = secrets.token_urlsafe(12)
        admin_user.set_password(generated)
        print("ADMIN_PASSWORD no definido; contrasena generada para 'admin':", generated)
    else:
        print("ADMIN_PASSWORD no definido; se conserva la contrasena actual de 'admin'")
    admin_user.is_staff = True
    admin_user.is_superuser = True
    admin_user.is_active = True
    admin_user.save()

    print("Configuracion de inicializacion completada exitosamente.")

if __name__ == '__main__':
    init()
