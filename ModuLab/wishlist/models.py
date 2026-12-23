from django.db import models
from django.conf import settings
from shop.models import Product


class UserWishlist(models.Model):
    """
    Favoritos persistentes en base de datos vinculados a un usuario autenticado.
    Permite que los favoritos se sincronicen entre dispositivos (PC, móvil, etc.).
    """
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='wishlist_items',
        verbose_name='Usuario'
    )
    product = models.ForeignKey(
        Product,
        on_delete=models.CASCADE,
        related_name='wishlisted_by',
        verbose_name='Producto'
    )
    created = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'Favorito de usuario'
        verbose_name_plural = 'Favoritos de usuario'
        unique_together = ('user', 'product')
        ordering = ['-created']

    def __str__(self):
        return f'{self.user.username} -> {self.product.name}'
