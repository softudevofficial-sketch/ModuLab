from django.db import models
from django.urls import reverse
from django.conf import settings
from django.contrib.humanize.templatetags.humanize import intcomma
from django.utils.text import slugify


class Profile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    image = models.ImageField(upload_to='users/%Y/%m/%d', blank=True)

    def __str__(self):
        return f'Perfil para el usuario {self.user.username}'


class HomeBanner(models.Model):
    title = models.CharField(max_length=200, blank=True, null=True, verbose_name="Título (Opcional)")
    image = models.ImageField(upload_to='banners/%Y/%m/%d', verbose_name="Imagen")
    active = models.BooleanField(default=True, verbose_name="Activo")
    order = models.PositiveIntegerField(default=0, verbose_name="Orden")

    class Meta:
        ordering = ['order']
        verbose_name = 'Banner de Inicio'
        verbose_name_plural = 'Banners de Inicio'

    def __str__(self):
        return self.title or f"Banner {self.id}"


class Category(models.Model):
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True)

    class Meta:
        ordering = ['name']
        indexes = [
            models.Index(fields=['name']),
        ]
        verbose_name = 'Categoría'
        verbose_name_plural = 'Categorías'

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("shop:category", args=[self.slug])


class SubCategory(models.Model):
    category = models.ForeignKey(
        Category,
        related_name='subcategories',
        on_delete=models.CASCADE
    )
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200, unique=True)

    class Meta:
        ordering = ['name']
        verbose_name = 'Subcategoría'
        verbose_name_plural = 'Subcategorías'

    def __str__(self):
        return f"{self.category.name} - {self.name}"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)


class Product(models.Model):
    category = models.ForeignKey(
        Category,
        related_name='products',
        on_delete=models.CASCADE
    )
    product_type = models.ForeignKey(
        SubCategory,
        related_name='products',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        verbose_name='Tipo de Producto'
    )
    name = models.CharField(max_length=200)
    slug = models.SlugField(max_length=200)
    brand = models.CharField(max_length=100, blank=True, null=True, verbose_name='Marca')
    model = models.CharField(max_length=100, blank=True, null=True, verbose_name='Modelo')
    format = models.CharField(max_length=100, blank=True, null=True, verbose_name='Formato')
    image = models.ImageField(
        upload_to='products/%Y/%m/%d',
        blank=True
    )
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    stock = models.PositiveIntegerField(default=0)
    available = models.BooleanField(default=True)
    total_likes = models.PositiveIntegerField(default=0, verbose_name='Total de Likes')
    created = models.DateTimeField(auto_now_add=True)
    updated = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'shop_models'
        ordering = ['name']
        indexes = [
            models.Index(fields=['slug']),
            models.Index(fields=['name']),
            models.Index(fields=['brand']),
            models.Index(fields=['format']),
            models.Index(fields=['-created']),
        ]
        verbose_name = 'Producto'
        verbose_name_plural = 'Productos'

    def __str__(self):
        return self.name

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name)
        super().save(*args, **kwargs)

    @property
    def price_cop(self):
        """Returns the price formatted as COP (e.g. $10.000)"""
        return f"${intcomma(int(self.price))}"

    @property
    def price_cop_clean(self):
        """Returns the price as COP without the $ symbol for JS concatenation"""
        return f"{intcomma(int(self.price))}"

    def get_absolute_url(self):
        return reverse('shop:product_detail', args=[self.id, self.slug])
