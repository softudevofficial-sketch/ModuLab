from django.conf import settings
from celery import shared_task
from django.core.mail import send_mail
from django.template.loader import render_to_string
from .models import Order


@shared_task
def order_created(order_id):
    """
    Task to send an e-mail notification when an order is
    successfully created.
    """
    order = Order.objects.get(id=order_id)
    subject = f'MyShop - Confirmación de tu pedido #{order.id}'
    
    # Contexto para el correo
    context = {
        'order': order,
        'site_url': settings.SITE_URL
    }
    
    # Renderizar versiones texto y HTML
    message = f'Hola {order.first_name},\n\n' \
              f'Tu pedido #{order.id} ha sido recibido con éxito.\n' \
              f'Total: ${order.get_total_cost()} COP'
              
    html_message = render_to_string('orders/order/email_notification.html', context)
    
    # Enviar al CLIENTE
    mail_sent = send_mail(
        subject,
        message,
        settings.EMAIL_HOST_USER,
        [order.email],
        html_message=html_message
    )

    # Enviar una copia al ADMINISTRADOR para aviso inmediato
    admin_subject = f'🛒 NUEVO PEDIDO MyShop #{order.id}'
    admin_body = f"Se ha generado un nuevo pedido.\n\nCliente: {order.first_name} {order.last_name}\nEmail: {order.email}\nTotal: ${order.get_total_cost()} COP"
    send_mail(admin_subject, admin_body, settings.EMAIL_HOST_USER, ['carabalijuan32@gmail.com'], fail_silently=True)

    return mail_sent