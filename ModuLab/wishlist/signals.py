from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver
from django.conf import settings


@receiver(user_logged_in)
def merge_wishlist_on_login(sender, request, user, **kwargs):
    """
    Cuando un usuario inicia sesión, fusionamos los favoritos de sesión
    (anónimos) con sus favoritos persistentes en la base de datos.
    Así no pierde los productos que agregó sin estar logueado.
    """
    session_wishlist = request.session.get(settings.WISHLIST_SESSION_ID, [])
    if session_wishlist:
        from .wishlist import Wishlist
        Wishlist.merge_session_wishlist_into_db(request, session_wishlist)
