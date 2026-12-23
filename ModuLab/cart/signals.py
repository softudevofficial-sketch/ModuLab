from django.contrib.auth.signals import user_logged_in
from django.dispatch import receiver
from django.conf import settings


@receiver(user_logged_in)
def merge_cart_on_login(sender, request, user, **kwargs):
    """
    Cuando un usuario inicia sesión, fusionamos el carrito de sesión
    (anónimo) con su carrito persistente en la base de datos.
    Así no pierde los productos que agregó sin estar logueado.
    """
    session_cart = request.session.get(settings.CART_SESSION_ID, {})
    if session_cart:
        from .cart import Cart
        Cart.merge_session_cart_into_db(request, session_cart)
