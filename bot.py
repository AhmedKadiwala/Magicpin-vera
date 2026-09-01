#!/usr/bin/env python3
import sys
import requests

from backend.app.schemas.merchant import MerchantContext
from backend.app.schemas.trigger import TriggerContext
from backend.app.schemas.customer import CustomerContext
from backend.app.services.tick_service import _compose_judged_message


def compose(category: dict, merchant: dict, trigger: dict, customer: dict | None = None) -> dict:
    """
    Challenge entrypoint: compose one deterministic Vera message from the
    category, merchant, trigger, and optional customer contexts.
    """
    merchant_ctx = MerchantContext(**merchant)
    trigger_ctx = TriggerContext(**trigger)
    customer_ctx = CustomerContext(**customer) if customer else None
    body = _compose_judged_message(
        merchant_ctx,
        trigger_ctx,
        customer_ctx,
        category or {},
        merchant or {},
    )
    send_as = 'merchant_on_behalf' if (trigger_ctx.scope == 'customer' or trigger_ctx.customer_id) else 'vera'
    cta = 'reply_yes_or_stop' if send_as == 'merchant_on_behalf' else 'reply_yes_to_proceed'
    return {
        'body': body,
        'cta': cta,
        'send_as': send_as,
        'suppression_key': trigger_ctx.suppression_key,
        'rationale': (
            f"{trigger_ctx.kind} composed from category={merchant_ctx.category_slug}, "
            f"merchant={merchant_ctx.merchant_id}, trigger={trigger_ctx.id}"
            f"{', customer=' + customer_ctx.customer_id if customer_ctx else ''}."
        ),
    }

def validate(bot_url='http://localhost:8080'):
    session = requests.Session()
    session.headers.update({'Content-Type': 'application/json'})
    try:
        res = session.get(f'{bot_url}/v1/healthz', timeout=5)
        print(f'Healthz: {res.status_code} {res.json()}')
        res = session.get(f'{bot_url}/v1/metadata', timeout=5)
        print(f'Metadata: {res.status_code} {res.json()}')
        print('Bot ready for judge simulator.')
    except Exception as e:
        print(f'Error: {e}')
        sys.exit(1)

if __name__ == '__main__':
    validate(sys.argv[1] if len(sys.argv) > 1 else 'http://localhost:8080')
