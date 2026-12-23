from decimal import Decimal
from django.db import models
from django.conf import settings
from django.utils import timezone
from datetime import timedelta
from shop.models import Product
from django.core.validators import MinValueValidator, \
                                   MaxValueValidator

class Order(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL,
                             related_name='orders',
                             on_delete=models.SET_NULL,
                             null=True,
                             blank=True)
    first_name = models.CharField(max_length=50)
    last_name = models.CharField(max_length=50)
    email = models.EmailField()
    address = models.CharField(max_length=250)
    postal_code = models.CharField(max_length=20)
    city = models.CharField(max_length=100)
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)
    paid = models.BooleanField(default=False)
    wompi_id = models.CharField(max_length=250, blank=True, null=True)
    wompi_reference = models.CharField(max_length=100, blank=True, null=True, db_index=True)
    discount = models.IntegerField(default=0,
                                   validators=[MinValueValidator(0),
                                       MaxValueValidator(100)])
    class Meta:
        ordering = ['-created']
        indexes = [
            models.Index(fields=['-created']),
        ]

    def __str__(self):
        return f'Order {self.id}'

    def get_total_cost_before_discount(self):
        return sum(item.get_cost() for item in self.items.all())

    def get_discount(self):
        total_cost = self.get_total_cost_before_discount()
        if self.discount:
            return total_cost * (self.discount / Decimal(100))
        return Decimal(0)
    
    def get_total_cost(self):
        total_cost = self.get_total_cost_before_discount()
        return total_cost - self.get_discount()

    def delete(self, *args, **kwargs):
        # Devolver stock de los productos antes de borrar el pedido
        for item in self.items.all():
            product = item.product
            product.stock += item.quantity
            product.save()
        super().delete(*args, **kwargs)

    @property
    def urgency(self):
        """Calcula el nivel de urgencia basado en la antigüedad del pedido."""
        diff = timezone.now() - self.created
        if diff < timedelta(hours=24):
            return {'label': 'Baja', 'color': 'success', 'level': 1}
        elif diff < timedelta(hours=48):
            return {'label': 'Media', 'color': 'warning', 'level': 2}
        else:
            return {'label': 'Alta', 'color': 'danger', 'level': 3}

    @property
    def urgency_priority(self):
        """Retorna un valor numérico para facilitar el ordenamiento (Alta=0, Media=1, Baja=2)."""
        level = self.urgency['level']
        if level == 3: return 0 # Alta
        if level == 2: return 1 # Media
        return 2 # Baja


class ActivityLog(models.Model):
    ACTION_CHOICES = (
        ('order', 'Pedido'),
        ('user', 'Usuario'),
        ('product', 'Producto'),
        ('system', 'Sistema'),
    )
    action_type = models.CharField(max_length=20, choices=ACTION_CHOICES, default='system')
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)
    icon = models.CharField(max_length=50, default='bi-info-circle')
    
    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.get_action_type_display()} - {self.created_at}"

class OrderItem(models.Model):
    order = models.ForeignKey(Order,
                              related_name='items',
                              on_delete=models.CASCADE)
    product = models.ForeignKey(Product,
                                related_name='order_items',
                                on_delete=models.CASCADE)
    price = models.DecimalField(max_digits=10,
                                decimal_places=2)
    quantity = models.PositiveIntegerField(default=1)

    def __str__(self):
        return str(self.id)

    def get_cost(self):
        return self.price * self.quantity