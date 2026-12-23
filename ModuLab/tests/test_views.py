import pytest
from django.urls import reverse
from shop.models import Category, Product

@pytest.mark.django_db
def test_product_list_view(client):
    category = Category.objects.create(name="Hoodies", slug="hoodies")
    Product.objects.create(
        category=category,
        name="HOODIE ASTROLLER",
        slug="hoodie-astroller",
        price=50000.00,
        available=True,
    )
    response = client.get(reverse("product_list"))
    assert response.status_code == 200
    data = response.json()
    assert len(data["products"]) == 1
    assert data["products"][0]["name"] == "HOODIE ASTROLLER"

@pytest.mark.django_db
def test_product_detail_view(client):
    category = Category.objects.create(name="Hoodies", slug="hoodies")
    product = Product.objects.create(
        category=category,
        name="HOODIE ASTROLLER",
        slug="hoodie-astroller",
        price=50000.00,
        available=True,
    )
    response = client.get(reverse("product_detail", args=[product.id]))
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "HOODIE ASTROLLER"
    assert data["available"] is True
