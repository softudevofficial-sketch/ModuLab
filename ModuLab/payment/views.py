import logging

import requests
from django.contrib import messages
from django.shortcuts import redirect, render
from django.urls import reverse

from orders.models import Order

from . import wompi

logger = logging.getLogger(__name__)


def _get_session_order(request):
    order_id = request.session.get('order_id')
    if not order_id:
        return None
    return Order.objects.filter(id=order_id).first()


def payment_process(request):
    order = _get_session_order(request)
    if order is None:
        messages.info(request, 'No hay un pedido pendiente de pago.')
        return redirect('cart:cart_detail')

    error = None

    if request.method == 'POST':
        if order.paid:
            messages.info(request, 'Este pedido ya está pagado.')
            return redirect('orders:order_created')

        redirect_url = request.build_absolute_uri(reverse('payment:completed'))
        try:
            reference = wompi.generate_reference(order.id)
            checkout_url = wompi.build_checkout_url(order, reference, redirect_url)
        except wompi.WompiConfigError as exc:
            logger.error('Wompi no está configurado: %s', exc)
            error = (
                'El pago en línea no está disponible en este momento. '
                'Inténtalo más tarde o contáctanos para completar tu compra.'
            )
        else:
            order.wompi_reference = reference
            order.save(update_fields=['wompi_reference'])
            return redirect(checkout_url)

    return render(request, 'payment/process.html', {
        'order': order,
        'wompi_configured': wompi.is_configured(),
        'error': error,
    })


def payment_completed(request):
    """Retorno del Checkout Web. Verifica la transacción contra la API de Wompi."""
    transaction_id = (request.GET.get('id') or '').strip()
    order = None
    status = 'UNKNOWN'
    transaction = None

    if transaction_id:
        try:
            transaction = wompi.fetch_transaction(transaction_id)
        except wompi.WompiConfigError as exc:
            logger.error('No se pudo consultar la transacción de Wompi: %s', exc)
        except (requests.RequestException, ValueError) as exc:
            logger.warning('Error consultando transacción %s en Wompi: %s', transaction_id, exc)
        else:
            if transaction:
                order, changed, status = wompi.apply_approved_transaction(transaction)
                if changed:
                    wompi.notify_payment_completed(order.id)
            else:
                logger.warning('Wompi no devolvió datos para la transacción %s', transaction_id)

    approved = status in ('APPROVED', 'ALREADY_PAID')
    failed = status in ('DECLINED', 'VOIDED', 'ERROR')
    pending = status == 'PENDING'

    return render(request, 'payment/completed.html', {
        'order': order,
        'status': status,
        'approved': approved,
        'failed': failed,
        'pending': pending,
        'transaction_id': transaction_id,
    })


def payment_canceled(request):
    order = _get_session_order(request)
    return render(request, 'payment/canceled.html', {'order': order})
