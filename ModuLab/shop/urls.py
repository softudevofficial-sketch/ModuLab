from django.urls import path
from . import views

app_name = "shop"

urlpatterns = [
    path("", views.index, name="index"),
    path("catalogo/", views.catalogo, name="catalogo"),
    path("categorias/", views.category_list, name="category_list"),
    path("products/", views.product_list, name="product_list"),
    path("products/<slug:category_slug>/", views.product_list, name="category"), 
    path("product/<int:id>/<slug:slug>/", views.product_detail, name="product_detail"),
    path("buscar/", views.product_search, name="product_search"),
    path("webhook/", views.whatsapp_webhook, name="whatsapp_webhook"),
    path("contacto/", views.contact, name="contact"),
    path("ajax/load-subcategories/", views.load_subcategories, name="ajax_load_subcategories"),
]


