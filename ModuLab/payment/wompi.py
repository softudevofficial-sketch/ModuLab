"""Integración con Wompi (Colombia) para pagos en línea.

Documentación oficial:
- Web Checkout: https://docs.wompi.co/docs/colombia/widget-checkout-web/
- Eventos (webhooks): https://docs.wompi.co/docs/colombia/eventos/
- Seguimiento de transacciones: https://docs.wompi.co/docs/colombia/seguimiento-de-transacciones/
"""

import hashlib
import hmac
import logging
import re
import secrets
from decimal import Decimal, ROUND_HALF_UP
from urllib.parse import urlencode

import requests
from django.conf import settings

logger = logging.getLogger(__name__)

CURRENCY = 'COP'


class WompiConfigError(Exception):
    """La integración de Wompi no tiene las llaves necesarias."""


def _setting(name, default=''):
    value = getattr(settings, name, default)
    return value if value not in (None, '') else default


def api_base():
    base = _setting('WOMPI_API_BASE')
    if base:
        return base.rstrip('/')
    env = str(_setting('WOMPI_ENV', 'sandbox')).lower()
    if env in ('prod', 'production'):
        return 'https://production.wompi.co/v1'
    return 'https://sandbox.wompi.co/v1'


def checkout_url():
    return _setting('WOMPI_CHECKOUT_URL', 'https://checkout.wompi.co/p/')


def is_configured():
    """True si están las llaves mínimas para iniciar un Checkout Web."""
    return bool(_setting('WOMPI_PUBLIC_KEY') and _setting('WOMPI_INTEGRITY_SECRET'))


def amount_in_cents(order):
    """Convierte el total del pedido (COP) a centavos que espera Wompi."""
    total = Decimal(order.get_total_cost())
    return int((total * 100).quantize(Decimal('1'), rounding=ROUND_HALF_UP))


def generate_reference(order_id):
    """Referencia única por intento de pago: ORD-<pedido>-<aleatorio>."""
    return f'ORD-{order_id}-{secrets.token_hex(5).upper()}'


def order_id_from_reference(reference):
    match = re.match(r'^ORD-(\d+)-', reference or '')
    return int(match.group(1)) if match else None


def integrity_signature(reference, amount_cents, currency=CURRENCY):
    """SHA256(referencia + monto_en_centavos + moneda + secreto de integridad)."""
    secret = _setting('WOMPI_INTEGRITY_SECRET')
    if not secret:
        raise WompiConfigError('Falta configurar WOMPI_INTEGRITY_SECRET.')
    raw = f'{reference}{amount_cents}{currency}{secret}'
    return hashlib.sha256(raw.encode('utf-8')).hexdigest()


def build_checkout_url(order, reference, redirect_url):
    """Construye la URL del Checkout Web de Wompi con la firma de integridad."""
    public_key = _setting('WOMPI_PUBLIC_KEY')
    if not public_key:
        raise WompiConfigError('Falta configurar WOMPI_PUBLIC_KEY.')
    cents = amount_in_cents(order)
    if cents <= 0:
        raise WompiConfigError('El total del pedido debe ser mayor que cero.')

    params = {
        'public-key': public_key,
        'currency': CURRENCY,
        'amount-in-cents': str(cents),
        'reference': reference,
        'signature:integrity': integrity_signature(reference, cents, CURRENCY),
        'redirect-url': redirect_url,
    }

    email = (order.email or '').strip()
    if email:
        params['customer-data:email'] = email
    full_name = f'{order.first_name} {order.last_name}'.strip()
    if full_name:
        params['customer-data:full-name'] = full_name

    return f'{checkout_url()}?{urlencode(params)}'


def _resolve_property(data, path):
    current = data
    for part in str(path).split('.'):
        if isinstance(current, dict) and part in current:
            current = current[part]
        else:
            return None
    return current


def compute_event_checksum(event):
    """Calcula el checksum del evento según la documentación de Wompi."""
    events_secret = _setting('WOMPI_EVENTS_SECRET')
    if not events_secret:
        raise WompiConfigError('Falta configurar WOMPI_EVENTS_SECRET.')

    signature = event.get('signature') or {}
    properties = signature.get('properties') or []
    data = event.get('data') or {}

    parts = []
    for prop in properties:
        value = _resolve_property(data, prop)
        if value is None:
            raise ValueError(f'Propiedad de firma inexistente: {prop}')
        parts.append(str(value))

    timestamp = event.get('timestamp')
    if timestamp is None:
        raise ValueError('El evento no incluye timestamp.')
    parts.append(str(timestamp))
    parts.append(events_secret)

    return hashlib.sha256(''.join(parts).encode('utf-8')).hexdigest().upper()


def verify_event_checksum(event, header_checksum=''):
    """Valida el checksum del webhook. Lanza WompiConfigError si falta el secreto."""
    expected = compute_event_checksum(event)
    signature = event.get('signature') or {}
    received = str(signature.get('checksum') or header_checksum or '').strip().upper()
    if not received:
        return False
    return hmac.compare_digest(expected, received)


def fetch_transaction(transaction_id):
    """Consulta una transacción en la API de Wompi usando la llave privada."""
    private_key = _setting('WOMPI_PRIVATE_KEY')
    if not private_key:
        raise WompiConfigError('Falta configurar WOMPI_PRIVATE_KEY.')
    if not transaction_id:
        raise ValueError('Falta el id de la transacción.')

    url = f'{api_base()}/transactions/{transaction_id}'
    response = requests.get(
        url,
        headers={'Authorization': f'Bearer {private_key}'},
        timeout=15,
    )
    response.raise_for_status()
    payload = response.json()
    return payload.get('data')


def find_order_for_reference(reference):
    """Busca el pedido asociado a una referencia de pago de Wompi."""
    from orders.models import Order

    reference = (reference or '').strip()
    if not reference:
        return None

    order = Order.objects.filter(wompi_reference=reference).first()
    if order is not None:
        return order

    order_id = order_id_from_reference(reference)
    if order_id is not None:
        return Order.objects.filter(pk=order_id).first()
    return None


def apply_approved_transaction(transaction):
    """Marca el pedido como pagado si la transacción está aprobada y coincide.

    Devuelve (order, changed, status). Es idempotente: si el pedido ya estaba
    pagado no vuelve a actualizarlo ni a devolver changed=True.
    """
    from orders.models import Order

    if not isinstance(transaction, dict):
        return None, False, 'INVALID'

    status = str(transaction.get('status') or 'UNKNOWN').upper()
    reference = str(transaction.get('reference') or '').strip()
    order = find_order_for_reference(reference)

    if status != 'APPROVED':
        return order, False, status

    if order is None:
        return None, False, 'ORDER_NOT_FOUND'

    if order.paid:
        return order, False, 'ALREADY_PAID'

    currency = transaction.get('currency') or CURRENCY
    if currency != CURRENCY:
        logger.warning('Wompi: moneda inesperada %s para pedido %s', currency, order.id)
        return order, False, 'CURRENCY_MISMATCH'

    try:
        paid_cents = int(transaction.get('amount_in_cents'))
    except (TypeError, ValueError):
        paid_cents = -1

    if paid_cents != amount_in_cents(order):
        logger.warning(
            'Wompi: monto no coincide para pedido %s (recibido %s, esperado %s)',
            order.id, paid_cents, amount_in_cents(order),
        )
        return order, False, 'AMOUNT_MISMATCH'

    updated = Order.objects.filter(pk=order.pk, paid=False).update(
        paid=True,
        wompi_id=str(transaction.get('id') or '')[:250],
        wompi_reference=reference[:100],
    )
    order.refresh_from_db()
    return order, bool(updated), 'APPROVED'


def notify_payment_completed(order_id):
    """Envía la factura por correo sin bloquear ni romper el webhook si falla."""
    from .tasks import payment_completed

    try:
        payment_completed(order_id)
    except Exception:
        logger.exception('No se pudo enviar la factura del pedido %s', order_id)
