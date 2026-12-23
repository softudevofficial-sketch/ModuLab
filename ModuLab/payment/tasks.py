from io import BytesIO
from celery import shared_task
import weasyprint
from django.template.loader import render_to_string
from django.core.mail import EmailMessage
from django.contrib.staticfiles import finders
from django.conf import settings
from orders.models import Order


@shared_task
def payment_completed(order_id):
    """
    Task to send an e-mail notification when an order is
    successfully paid.
    """
    order = Order.objects.get(id=order_id)
    # create invoice e-mail
    subject = f'MobiLab - Factura del pedido #{order.id}'
    message = (
        f'Hola {order.first_name},\n\n'
        f'Gracias por tu compra. Adjuntamos la factura de tu pedido #{order.id} '
        f'por un total de ${order.get_total_cost()} COP.\n\n'
        f'Equipo MobiLab'
    )
    email = EmailMessage(subject,
                         message,
                         settings.EMAIL_HOST_USER or settings.DEFAULT_FROM_EMAIL or 'admin@myshop.com',
                         [order.email])
    # generate PDF
    html = render_to_string('orders/order/pdf.html', {'order': order})
    out = BytesIO()
    stylesheets=[weasyprint.CSS(finders.find('css/pdf.css'))]
    weasyprint.HTML(string=html).write_pdf(out,
                                           stylesheets=stylesheets)
    # attach PDF file
    email.attach(f'order_{order.id}.pdf',
                 out.getvalue(),
                 'application/pdf')
    # send e-mail
    email.send()
