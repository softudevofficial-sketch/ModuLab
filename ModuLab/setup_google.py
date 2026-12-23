import os
import django

# Set up Django environment
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'myshop.settings')
django.setup()

from django.contrib.sites.models import Site
from allauth.socialaccount.models import SocialApp

def setup():
    print("Configuración de Autenticación con Google (Django Allauth)")
    print("---------------------------------------------------------")
    
    # 1. Configure the Site
    domain = '127.0.0.1:8000'
    name = 'MyShop Local'
    
    try:
        site = Site.objects.get(id=1)
        site.domain = domain
        site.name = name
        site.save()
        print(f"✅ Sitio (ID=1) actualizado a: {domain}")
    except Site.DoesNotExist:
        site = Site.objects.create(domain=domain, name=name)
        print(f"✅ Sitio creado: {domain}")

    # 2. Get Google Credentials from user
    print("\nIngrese sus credenciales de Google OAuth:")
    print("(Si no las tiene, vaya a https://console.cloud.google.com/apis/credentials)")
    client_id = input("Client ID: ").strip()
    secret = input("Client Secret: ").strip()

    if not client_id or not secret:
        print("❌ Error: Client ID y Client Secret son requeridos.")
        return

    # 3. Create or Update SocialApp
    app, created = SocialApp.objects.get_or_create(
        provider='google',
        defaults={
            'name': 'Google Auth',
            'client_id': client_id,
            'secret': secret,
        }
    )

    if not created:
        app.client_id = client_id
        app.secret = secret
        app.name = 'Google Auth'
        app.save()
        print("✅ Aplicación Google actualizada con nuevas credenciales.")
    else:
        print("✅ Aplicación Google creada.")

    # 4. Link Site to App
    if site not in app.sites.all():
        app.sites.add(site)
        print("✅ Sitio vinculado a la aplicación Google.")
    else:
        print("ℹ️ El sitio ya estaba vinculado.")

    print("\n---------------------------------------------------------")
    print("¡Configuración completada exitosamente!")
    print(f"Asegúrese de agregar esta URL a sus 'Authorized redirect URIs' en Google Cloud Console:")
    print(f"http://{domain}/accounts/google/login/callback/")

if __name__ == '__main__':
    setup()
