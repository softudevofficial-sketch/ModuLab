import pytest
from shop.models import Category, Product

@pytest.mark.django_db
def test_create_category_and_product():
    category = Category.objects.create(name="Hoodies", slug="hoodies")
    product = Product.objects.create(
        category=category,
        name="HOODIE ASTROLLER",
        slug="hoodie-astroller",
        description="Compra nuestro Hoodie edición limitada ASTROLLER",
        price=50000.00,
        available=True,
    )

    assert product.name == "HOODIE ASTROLLER"
    assert product.category.name == "Hoodies"
    assert product.available is True