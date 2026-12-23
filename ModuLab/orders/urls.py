from django.urls import path
from . import views

app_name = 'orders'

urlpatterns = [
    path('create/', views.order_create, name='order_create'),
    path('created/', views.order_created_view, name='order_created'),
    path('admin/order/<int:order_id>/pdf/',
         views.admin_order_pdf,
         name='admin_order_pdf'),
    path('list/', views.order_list, name='order_list'),
    path('profile/', views.user_profile, name='user_profile'),
]