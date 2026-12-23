from django.db import models
from django.conf import settings
from shop.models import Product


class UserCart(models.Model):
    """
    Carrito persistente en base de datos vinculado a un usuario autenticado.
    Permite que el carrito se sincronice entre dispositivos.
    """
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='db_cart',
        verbose_name='Usuario'
    )
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = 'Carrito de usuario'
        verbose_name_plural = 'Carritos de usuario'

    def __str__(self):
        return f'Carrito de {self.user.username}'


class UserCartItem(models.Model):
    """
    Ítem individual dentro del carrito persistente de un usuario.
    """
    cart = models.ForeignKey(
        UserCart,
        on_delete=models.CASCADE,
        related_name='items',
        verbose_name='Carrito'
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='cart_items',
        verbose_name='Producto'
    )
    quantity = models.PositiveIntegerField(default=1, verbose_name='Cantidad')
    price = models.DecimalField(
        max_digits=10, decimal_places=2, verbose_name='Precio unitario'
    )

    class Meta:
        verbose_name = 'Ítem de carrito'
        verbose_name_plural = 'Ítems de carrito'
        unique_together = ('cart', 'product')

    def __str__(self):
        return f'{self.quantity} x {self.product.name}'
