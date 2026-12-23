import json
import logging

from django.http import HttpResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from . import wompi

logger = logging.getLogger(__name__)


@csrf_exempt
@require_POST
def wompi_webhook(request):
    """Recibe los eventos de Wompi (transaction.updated) y valida su firma."""
    try:
        event = json.loads(request.body.decode('utf-8'))
    except (ValueError, UnicodeDecodeError):
        return HttpResponse(status=400)

    if not isinstance(event, dict):
        return HttpResponse(status=400)

    try:
        valid = wompi.verify_event_checksum(event, request.headers.get('X-Event-Checksum', ''))
    except wompi.WompiConfigError as exc:
        logger.error('Webhook Wompi sin configurar: %s', exc)
        return HttpResponse(status=500)
    except ValueError as exc:
        logger.warning('Evento Wompi con propiedades inválidas: %s', exc)
        return HttpResponse(status=400)

    if not valid:
        logger.warning('Webhook Wompi con firma inválida')
        return HttpResponse(status=401)

    if event.get('event') == 'transaction.updated':
        transaction = (event.get('data') or {}).get('transaction') or {}
        order, changed, status = wompi.apply_approved_transaction(transaction)
        if changed and order is not None:
            wompi.notify_payment_completed(order.id)
            logger.info('Pedido %s marcado como pagado vía Wompi (%s)', order.id, status)
        elif status not in ('APPROVED', 'ALREADY_PAID'):
            logger.info('Evento Wompi ignorado: estado %s', status)

    return HttpResponse(status=200)
