"""
URL configuration for myshop project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/4.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from django.contrib.auth import views as auth_views


from django.views.generic import TemplateView
from orders.views import custom_admin_dashboard, custom_admin_orders, custom_admin_users, admin_order_detail
from orders.views import custom_admin_user_create, custom_admin_user_edit, custom_admin_user_delete
from orders.views import custom_admin_products, custom_admin_product_create, custom_admin_product_edit, custom_admin_product_delete
from orders.views import custom_admin_order_create, custom_admin_order_edit, custom_admin_order_delete
from orders.views import custom_admin_category_create, custom_admin_category_edit, custom_admin_category_delete
from orders.views import custom_admin_subcategory_create, custom_admin_subcategory_edit, custom_admin_subcategory_delete
from orders.views import custom_admin_search, custom_admin_settings, custom_admin_password_change, custom_admin_clear_notifications, custom_admin_delete_notification
from orders.views import custom_admin_banners, custom_admin_banner_create, custom_admin_banner_edit, custom_admin_banner_delete

urlpatterns = [
    path('admin-login/', auth_views.LoginView.as_view(template_name='admin_login.html', next_page='custom_admin_dashboard'), name='custom_admin_login'),
    path('admin-dashboard/', custom_admin_dashboard, name='custom_admin_dashboard'),
    path('admin-buscar/', custom_admin_search, name='custom_admin_search'),
    path('admin-ajustes/', custom_admin_settings, name='custom_admin_settings'),
    path('admin-ajustes/password/', custom_admin_password_change, name='custom_admin_password_change'),
    
    path('admin-pedidos/', custom_admin_orders, name='custom_admin_orders'),
    path('admin-pedidos/detalle/<int:order_id>/', admin_order_detail, name='custom_admin_order_detail'),
    path('admin-pedidos/nuevo/', custom_admin_order_create, name='custom_admin_order_create'),
    path('admin-pedidos/editar/<int:order_id>/', custom_admin_order_edit, name='custom_admin_order_edit'),
    path('admin-pedidos/eliminar/<int:order_id>/', custom_admin_order_delete, name='custom_admin_order_delete'),
    
    path('admin-notificaciones/eliminar-todas/', custom_admin_clear_notifications, name='custom_admin_clear_notifications'),
    path('admin-notificaciones/eliminar/<int:log_id>/', custom_admin_delete_notification, name='custom_admin_delete_notification'),
    
    path('admin-usuarios/', custom_admin_users, name='custom_admin_users'),
    path('admin-usuarios/nuevo/', custom_admin_user_create, name='custom_admin_user_create'),
    path('admin-usuarios/editar/<int:user_id>/', custom_admin_user_edit, name='custom_admin_user_edit'),
    path('admin-usuarios/eliminar/<int:user_id>/', custom_admin_user_delete, name='custom_admin_user_delete'),
    
    path('admin-productos/', custom_admin_products, name='custom_admin_products'),
    path('admin-productos/nuevo/', custom_admin_product_create, name='custom_admin_product_create'),
    path('admin-productos/editar/<int:product_id>/', custom_admin_product_edit, name='custom_admin_product_edit'),
    path('admin-productos/eliminar/<int:product_id>/', custom_admin_product_delete, name='custom_admin_product_delete'),
    
    path('admin-categorias/nueva/', custom_admin_category_create, name='custom_admin_category_create'),
    path('admin-categorias/editar/<int:category_id>/', custom_admin_category_edit, name='custom_admin_category_edit'),
    path('admin-categorias/eliminar/<int:category_id>/', custom_admin_category_delete, name='custom_admin_category_delete'),
    
    path('admin-subcategorias/nueva/', custom_admin_subcategory_create, name='custom_admin_subcategory_create'),
    path('admin-subcategorias/editar/<int:subcategory_id>/', custom_admin_subcategory_edit, name='custom_admin_subcategory_edit'),
    path('admin-subcategorias/eliminar/<int:subcategory_id>/', custom_admin_subcategory_delete, name='custom_admin_subcategory_delete'),

    
    path('admin-banners/', custom_admin_banners, name='custom_admin_banners'),
    path('admin-banners/nuevo/', custom_admin_banner_create, name='custom_admin_banner_create'),
    path('admin-banners/editar/<int:banner_id>/', custom_admin_banner_edit, name='custom_admin_banner_edit'),
    path('admin-banners/eliminar/<int:banner_id>/', custom_admin_banner_delete, name='custom_admin_banner_delete'),
    
    path('admin/', admin.site.urls),
    path('cart/', include('cart.urls', namespace='cart')),
    path('orders/', include('orders.urls', namespace='orders')),
    path('payment/', include('payment.urls', namespace='payment')),
    path('accounts/', include('allauth.urls')),
    path('webpush/', include('webpush.urls')),
    path('', include('shop.urls', namespace='shop')),
]

if settings.DEBUG:
    urlpatterns += static(
        settings.MEDIA_URL, document_root=settings.MEDIA_ROOT
    )