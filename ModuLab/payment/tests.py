import hashlib
import json
from decimal import Decimal
from unittest import mock
from urllib.parse import parse_qs, urlparse

import requests
from django.test import TestCase, override_settings
from django.urls import reverse

from orders.models import Order, OrderItem
from shop.models import Category, Product

from . import wompi

WOMPI_TEST_SETTINGS = {
    'WOMPI_ENV': 'sandbox',
    'WOMPI_PUBLIC_KEY': 'pub_test_123',
    'WOMPI_PRIVATE_KEY': 'prv_test_123',
    'WOMPI_INTEGRITY_SECRET': 'test_integrity_abc',
    'WOMPI_EVENTS_SECRET': 'test_events_xyz',
    'WOMPI_API_BASE': '',
    'WOMPI_CHECKOUT_URL': 'https://checkout.wompi.co/p/',
}


class WompiBaseTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.category = Category.objects.create(name='Pruebas', slug='pruebas')
        cls.product = Product.objects.create(
            category=cls.category,
            name='Producto de prueba',
            slug='producto-de-prueba',
            price=Decimal('500000.00'),
            stock=10,
        )
        cls.order = Order.objects.create(
            first_name='Ana',
            last_name='Pérez',
            email='ana@example.com',
            address='Calle 1 # 2-3',
            postal_code='110111',
            city='Bogotá',
            discount=10,
        )
        OrderItem.objects.create(
            order=cls.order,
            product=cls.product,
            price=Decimal('500000.00'),
            quantity=3,
        )
        # Subtotal 1.500.000 COP, descuento 10% → total 1.350.000 COP
        cls.expected_cents = 135000000


@override_settings(**WOMPI_TEST_SETTINGS)
class WompiHelpersTests(WompiBaseTestCase):
    def test_amount_in_cents(self):
        self.assertEqual(wompi.amount_in_cents(self.order), self.expected_cents)

        self.product.price = Decimal('19999.99')
        self.product.save()
        item = self.order.items.first()
        item.price = Decimal('19999.99')
        item.quantity = 1
        item.save()
        self.order.discount = 0
        self.order.save()
        expected = int((Decimal('19999.99') * 100).quantize(Decimal('1')))
        self.assertEqual(wompi.amount_in_cents(self.order), expected)

    def test_integrity_signature_matches_docs_formula(self):
        raw = f'ORD-1-ABC{self.expected_cents}COPtest_integrity_abc'
        expected = hashlib.sha256(raw.encode('utf-8')).hexdigest()
        signature = wompi.integrity_signature('ORD-1-ABC', self.expected_cents, 'COP')
        self.assertEqual(signature, expected)
        self.assertEqual(len(signature), 64)

    def test_generate_reference_and_parse_order_id(self):
        reference = wompi.generate_reference(42)
        self.assertTrue(reference.startswith('ORD-42-'))
        self.assertEqual(wompi.order_id_from_reference(reference), 42)
        self.assertIsNone(wompi.order_id_from_reference('OTRA-COSA'))

    def test_build_checkout_url(self):
        reference = 'ORD-7-XYZ'
        url = wompi.build_checkout_url(self.order, reference, 'https://mitienda.co/payment/completed/')
        parsed = urlparse(url)
        self.assertEqual(f'{parsed.scheme}://{parsed.netloc}{parsed.path}', 'https://checkout.wompi.co/p/')
        params = parse_qs(parsed.query)
        self.assertEqual(params['public-key'], ['pub_test_123'])
        self.assertEqual(params['currency'], ['COP'])
        self.assertEqual(params['amount-in-cents'], [str(self.expected_cents)])
        self.assertEqual(params['reference'], [reference])
        self.assertEqual(params['redirect-url'], ['https://mitienda.co/payment/completed/'])
        self.assertEqual(params['customer-data:email'], ['ana@example.com'])
        self.assertEqual(params['customer-data:full-name'], ['Ana Pérez'])
        self.assertEqual(
            params['signature:integrity'],
            [wompi.integrity_signature(reference, self.expected_cents)],
        )

    def test_build_checkout_url_requires_public_key(self):
        with override_settings(WOMPI_PUBLIC_KEY=''):
            self.assertFalse(wompi.is_configured())
            with self.assertRaises(wompi.WompiConfigError):
                wompi.build_checkout_url(self.order, 'ORD-7-XYZ', 'https://mitienda.co/')

    def test_compute_event_checksum(self):
        event = {
            'event': 'transaction.updated',
            'data': {
                'transaction': {
                    'id': '1234-1610641025-49201',
                    'status': 'APPROVED',
                    'amount_in_cents': 4490000,
                }
            },
            'signature': {
                'properties': ['transaction.id', 'transaction.status', 'transaction.amount_in_cents'],
            },
            'timestamp': 1530291411,
        }
        raw = '1234-1610641025-49201APPROVED44900001530291411test_events_xyz'
        expected = hashlib.sha256(raw.encode('utf-8')).hexdigest().upper()
        self.assertEqual(wompi.compute_event_checksum(event), expected)

        event['signature']['checksum'] = expected
        self.assertTrue(wompi.verify_event_checksum(event))
        self.assertTrue(wompi.verify_event_checksum(event, header_checksum=expected.lower()))
        event['signature']['checksum'] = 'F' * 64
        self.assertFalse(wompi.verify_event_checksum(event))


@override_settings(**WOMPI_TEST_SETTINGS)
class WompiCheckoutViewTests(WompiBaseTestCase):
    def _set_session_order(self, client):
        # DualSessionMiddleware usa la cookie frontend_sessionid para el sitio público.
        session = client.session
        session['order_id'] = self.order.id
        session.save()
        client.cookies['frontend_sessionid'] = session.session_key

    def test_process_without_session_order_redirects_to_cart(self):
        response = self.client.get(reverse('payment:process'))
        self.assertRedirects(response, reverse('cart:cart_detail'))

    def test_process_get_renders_summary(self):
        self._set_session_order(self.client)
        response = self.client.get(reverse('payment:process'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Pagar con Wompi')
        self.assertContains(response, f'ORD-{self.order.id}')
        self.assertContains(response, '1.350.000')
        self.assertContains(response, self.order.first_name)

    def test_process_post_redirects_to_signed_wompi_checkout(self):
        self._set_session_order(self.client)
        response = self.client.post(reverse('payment:process'))
        self.assertEqual(response.status_code, 302)
        self.order.refresh_from_db()

        parsed = urlparse(response['Location'])
        self.assertEqual(parsed.netloc, 'checkout.wompi.co')
        self.assertEqual(parsed.path, '/p/')
        params = parse_qs(parsed.query)
        self.assertEqual(params['reference'], [self.order.wompi_reference])
        self.assertEqual(params['amount-in-cents'], [str(self.expected_cents)])
        self.assertEqual(params['currency'], ['COP'])
        self.assertEqual(
            params['signature:integrity'],
            [wompi.integrity_signature(self.order.wompi_reference, self.expected_cents)],
        )
        self.assertTrue(params['redirect-url'][0].endswith(reverse('payment:completed')))

    def test_process_post_paid_order_redirects_to_order(self):
        self._set_session_order(self.client)
        Order.objects.filter(pk=self.order.pk).update(paid=True)
        response = self.client.post(reverse('payment:process'))
        self.assertRedirects(response, reverse('orders:order_created'))

    def test_process_get_not_configured_shows_notice(self):
        self._set_session_order(self.client)
        with override_settings(WOMPI_PUBLIC_KEY=''):
            response = self.client.get(reverse('payment:process'))
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'Pagar con Wompi')
        self.assertContains(response, 'no está disponible')

    @mock.patch('payment.views.wompi.notify_payment_completed')
    @mock.patch('payment.views.wompi.fetch_transaction')
    def test_completed_approved_transaction_marks_order_paid(self, fetch_mock, notify_mock):
        self._set_session_order(self.client)
        fetch_mock.return_value = {
            'id': 'tx-001',
            'status': 'APPROVED',
            'reference': f'ORD-{self.order.id}-ABC123',
            'amount_in_cents': self.expected_cents,
            'currency': 'COP',
        }
        response = self.client.get(reverse('payment:completed'), {'id': 'tx-001'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, '¡Pago aprobado!')
        self.order.refresh_from_db()
        self.assertTrue(self.order.paid)
        self.assertEqual(self.order.wompi_id, 'tx-001')
        self.assertEqual(self.order.wompi_reference, f'ORD-{self.order.id}-ABC123')
        notify_mock.assert_called_once_with(self.order.id)

    @mock.patch('payment.views.wompi.notify_payment_completed')
    @mock.patch('payment.views.wompi.fetch_transaction')
    def test_completed_declined_transaction_keeps_order_unpaid(self, fetch_mock, notify_mock):
        fetch_mock.return_value = {
            'id': 'tx-002',
            'status': 'DECLINED',
            'reference': f'ORD-{self.order.id}-ABC123',
            'amount_in_cents': self.expected_cents,
            'currency': 'COP',
        }
        response = self.client.get(reverse('payment:completed'), {'id': 'tx-002'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'no fue aprobado')
        self.order.refresh_from_db()
        self.assertFalse(self.order.paid)
        self.assertIsNone(self.order.wompi_id)
        notify_mock.assert_not_called()

    @mock.patch('payment.views.wompi.fetch_transaction', side_effect=requests.exceptions.ConnectionError('boom'))
    def test_completed_api_error_is_handled(self, fetch_mock):
        response = self.client.get(reverse('payment:completed'), {'id': 'tx-003'})
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Estamos confirmando tu pago')
        self.order.refresh_from_db()
        self.assertFalse(self.order.paid)

    def test_completed_without_transaction_id(self):
        response = self.client.get(reverse('payment:completed'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Estamos confirmando tu pago')

    def test_order_created_page_offers_wompi_payment(self):
        self._set_session_order(self.client)
        response = self.client.get(reverse('orders:order_created'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Pagar')
        self.assertContains(response, 'con Wompi')
        self.assertContains(response, reverse('payment:process'))

    def test_canceled_renders(self):
        self._set_session_order(self.client)
        response = self.client.get(reverse('payment:canceled'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Reintentar pago con Wompi')


@override_settings(**WOMPI_TEST_SETTINGS)
class WompiWebhookTests(WompiBaseTestCase):
    def _event(self, status='APPROVED', amount=None, reference=None, order_id=None, tx_id='tx-100'):
        reference = reference or f'ORD-{order_id or self.order.id}-REF1'
        return {
            'event': 'transaction.updated',
            'data': {
                'transaction': {
                    'id': tx_id,
                    'status': status,
                    'reference': reference,
                    'amount_in_cents': self.expected_cents if amount is None else amount,
                    'currency': 'COP',
                    'customer_email': self.order.email,
                }
            },
            'environment': 'test',
            'signature': {
                'properties': ['transaction.id', 'transaction.status', 'transaction.amount_in_cents'],
            },
            'timestamp': 1700000000,
            'sent_at': '2024-01-01T00:00:00.000Z',
        }

    def _post(self, event, header_checksum=None, with_body_checksum=True):
        payload = json.loads(json.dumps(event))
        if with_body_checksum:
            payload['signature']['checksum'] = wompi.compute_event_checksum(payload)
        headers = {}
        if header_checksum:
            headers['HTTP_X_EVENT_CHECKSUM'] = header_checksum
        return self.client.post(
            reverse('payment:wompi-webhook'),
            data=json.dumps(payload),
            content_type='application/json',
            **headers,
        )

    @mock.patch('payment.wompi.notify_payment_completed')
    def test_approved_event_marks_paid_and_is_idempotent(self, notify_mock):
        event = self._event(tx_id='tx-555')
        response = self._post(event)
        self.assertEqual(response.status_code, 200)
        self.order.refresh_from_db()
        self.assertTrue(self.order.paid)
        self.assertEqual(self.order.wompi_id, 'tx-555')
        notify_mock.assert_called_once_with(self.order.id)

        # Wompi reintenta el mismo evento: no debe duplicar la factura.
        response = self._post(event)
        self.assertEqual(response.status_code, 200)
        notify_mock.assert_called_once_with(self.order.id)

    def test_invalid_checksum_is_rejected(self):
        event = self._event()
        event['signature']['checksum'] = 'A' * 64
        response = self._post(event, with_body_checksum=False)
        self.assertEqual(response.status_code, 401)
        self.order.refresh_from_db()
        self.assertFalse(self.order.paid)

    def test_tampered_amount_is_rejected(self):
        event = self._event()
        payload = json.loads(json.dumps(event))
        payload['signature']['checksum'] = wompi.compute_event_checksum(payload)
        payload['data']['transaction']['amount_in_cents'] = 1
        response = self.client.post(
            reverse('payment:wompi-webhook'),
            data=json.dumps(payload),
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 401)
        self.order.refresh_from_db()
        self.assertFalse(self.order.paid)

    @mock.patch('payment.wompi.notify_payment_completed')
    def test_header_checksum_is_accepted(self, notify_mock):
        event = {
            'event': 'transaction.updated',
            'data': {'transaction': {
                'id': 'tx-777', 'status': 'APPROVED',
                'reference': f'ORD-{self.order.id}-HDR',
                'amount_in_cents': self.expected_cents, 'currency': 'COP',
            }},
            'signature': {
                'properties': ['transaction.id', 'transaction.status', 'transaction.amount_in_cents'],
            },
            'timestamp': 1700000000,
        }
        checksum = wompi.compute_event_checksum(event)
        response = self._post(event, header_checksum=checksum, with_body_checksum=False)
        self.assertEqual(response.status_code, 200)
        self.order.refresh_from_db()
        self.assertTrue(self.order.paid)
        notify_mock.assert_called_once_with(self.order.id)

    @mock.patch('payment.wompi.notify_payment_completed')
    def test_declined_event_does_not_mark_paid(self, notify_mock):
        response = self._post(self._event(status='DECLINED'))
        self.assertEqual(response.status_code, 200)
        self.order.refresh_from_db()
        self.assertFalse(self.order.paid)
        notify_mock.assert_not_called()

    @mock.patch('payment.wompi.notify_payment_completed')
    def test_wrong_amount_does_not_mark_paid(self, notify_mock):
        response = self._post(self._event(amount=self.expected_cents - 100))
        self.assertEqual(response.status_code, 200)
        self.order.refresh_from_db()
        self.assertFalse(self.order.paid)
        notify_mock.assert_not_called()

    @mock.patch('payment.wompi.notify_payment_completed')
    def test_wrong_currency_does_not_mark_paid(self, notify_mock):
        event = self._event()
        event['data']['transaction']['currency'] = 'USD'
        response = self._post(event)
        self.assertEqual(response.status_code, 200)
        self.order.refresh_from_db()
        self.assertFalse(self.order.paid)
        notify_mock.assert_not_called()

    @mock.patch('payment.wompi.notify_payment_completed')
    def test_unknown_order_does_not_crash(self, notify_mock):
        event = self._event(reference='ORD-999999-NOPE')
        event['signature']['checksum'] = wompi.compute_event_checksum(event)
        response = self._post(event, with_body_checksum=False)
        self.assertEqual(response.status_code, 200)
        notify_mock.assert_not_called()

    def test_missing_events_secret_returns_500(self):
        with override_settings(WOMPI_EVENTS_SECRET=''):
            response = self._post(self._event(), with_body_checksum=False)
        self.assertEqual(response.status_code, 500)
        self.order.refresh_from_db()
        self.assertFalse(self.order.paid)

    def test_other_events_are_acknowledged(self):
        event = self._event()
        event['event'] = 'nequi_token.updated'
        event['data'] = {'token': {'id': 't-1', 'status': 'APPROVED'}}
        event['signature']['properties'] = ['token.id', 'token.status']
        response = self._post(event)
        self.assertEqual(response.status_code, 200)

    def test_malformed_json_returns_400(self):
        response = self.client.post(
            reverse('payment:wompi-webhook'), data='no-es-json',
            content_type='application/json',
        )
        self.assertEqual(response.status_code, 400)

    def test_get_not_allowed(self):
        response = self.client.get(reverse('payment:wompi-webhook'))
        self.assertEqual(response.status_code, 405)
