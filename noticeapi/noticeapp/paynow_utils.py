"""Paynow express checkout helper using the bundled Paynow SDK (lightweight wrapper).

This mirrors the helper in the attached guide and is resilient when the SDK is not installed.
"""
from typing import Tuple, Optional
import os
from django.conf import settings
import logging

logger = logging.getLogger(__name__)

try:
    from paynow.model import Paynow, Payment as PaynowPayment
except Exception:
    Paynow = None
    PaynowPayment = None


def _get_paynow_client() -> Optional[Paynow]:
    if Paynow is None:
        return None
    integration_id = os.getenv('PAYNOW_ID') or getattr(settings, 'PAYNOW_INTEGRATION_ID', '')
    integration_key = os.getenv('PAYNOW_KEY') or getattr(settings, 'PAYNOW_INTEGRATION_KEY', '')
    return_url = os.getenv('PAYNOW_RETURN_URL') or getattr(settings, 'PAYNOW_RETURN_URL', '')
    result_url = os.getenv('PAYNOW_RESULT_URL') or getattr(settings, 'PAYNOW_RESULT_URL', '')
    if not integration_id or not integration_key:
        return None
    return Paynow(integration_id, integration_key, return_url, result_url)


def initiate_mobile_checkout(reference: str, amount: float, auth_email: str, phone: str, method: str) -> Tuple[bool, str, Optional[dict]]:
    if Paynow is None:
        logger.error('Paynow SDK not importable')
        return False, 'Paynow SDK not importable', None

    client = _get_paynow_client()
    if client is None:
        logger.error('Paynow credentials not found')
        return False, 'Paynow credentials missing', None

    try:
        payment = client.create_payment(reference, auth_email)
        payment.add('Payment', float(amount))

        response = client.send_mobile(payment, phone, method.lower())

        if not getattr(response, 'success', False):
            return False, getattr(response, 'error', 'Paynow initiation failed'), None

        meta = {
            'poll_url': getattr(response, 'poll_url', None),
            'paynow_reference': response.data.get('paynowreference') if getattr(response, 'data', None) else None,
            'instructions': getattr(response, 'instruction', getattr(response, 'instructions', None))
        }

        return True, 'Initiated', meta

    except Exception as e:
        logger.exception('Error initiating mobile checkout')
        return False, str(e), None


def check_transaction_status(poll_url: str) -> Tuple[bool, str, Optional[dict]]:
    if Paynow is None:
        return False, 'Paynow SDK not importable', None
    client = _get_paynow_client()
    if client is None:
        return False, 'Paynow credentials missing', None
    try:
        status = client.check_transaction_status(poll_url)
        status_dict = {
            'paid': getattr(status, 'paid', False),
            'status': getattr(status, 'status', ''),
            'amount': getattr(status, 'amount', None),
            'reference': getattr(status, 'reference', None),
            'paynow_reference': getattr(status, 'paynow_reference', None)
        }
        return True, 'OK', status_dict
    except Exception as e:
        return False, str(e), None
