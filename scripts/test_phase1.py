import sys
import os
import time
import threading
import json
from urllib import request as urlrequest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from backend.app.server import run_server
from backend.app.core.config import settings

def test_backend():
    port = 8089
    server_thread = threading.Thread(target=run_server, kwargs={'host': '127.0.0.1', 'port': port}, daemon=True)
    server_thread.start()
    time.sleep(0.5)
    
    base_url = f'http://127.0.0.1:{port}'
    print(f'Testing backend at {base_url}...')

    # 1. Test /v1/healthz
    res = urlrequest.urlopen(f'{base_url}/v1/healthz')
    data = json.loads(res.read().decode('utf-8'))
    assert data['status'] == 'ok'
    print('[PASS] GET /v1/healthz:', data)

    # 2. Test /v1/metadata
    res = urlrequest.urlopen(f'{base_url}/v1/metadata')
    data = json.loads(res.read().decode('utf-8'))
    assert 'team_name' in data
    print('[PASS] GET /v1/metadata:', data['team_name'])

    # 3. Test /v1/context (Push Category)
    cat_payload = {
        "scope": "category",
        "context_id": "dentists",
        "version": 1,
        "payload": {
            "slug": "dentists",
            "voice": {"tone": "peer_clinical", "vocab_allowed": ["fluoride"], "taboos": ["cure"]},
            "peer_stats": {"avg_rating": 4.4, "avg_reviews": 62, "avg_ctr": 0.030},
            "digest": [{"id": "d_001", "kind": "research", "title": "3-mo fluoride recall cuts caries 38%", "source": "JIDA Oct", "summary": "Fluoride recall cuts caries"}]
        },
        "delivered_at": "2026-08-25T10:00:00Z"
    }
    req = urlrequest.Request(f'{base_url}/v1/context', data=json.dumps(cat_payload).encode('utf-8'), headers={'Content-Type': 'application/json'})
    res = urlrequest.urlopen(req)
    data = json.loads(res.read().decode('utf-8'))
    assert data['accepted'] == True
    print('[PASS] POST /v1/context (category):', data)

    # 4. Test /v1/context (Push Merchant)
    m_payload = {
        "scope": "merchant",
        "context_id": "m_001_drmeera",
        "version": 1,
        "payload": {
            "merchant_id": "m_001_drmeera",
            "category_slug": "dentists",
            "identity": {"name": "Dr. Meera's Dental Clinic", "city": "Delhi", "locality": "Lajpat Nagar", "owner_first_name": "Meera"},
            "performance": {"window_days": 30, "views": 2410, "calls": 18, "ctr": 0.021},
            "signals": ["ctr_below_peer_median"]
        },
        "delivered_at": "2026-08-25T10:00:00Z"
    }
    req = urlrequest.Request(f'{base_url}/v1/context', data=json.dumps(m_payload).encode('utf-8'), headers={'Content-Type': 'application/json'})
    res = urlrequest.urlopen(req)
    data = json.loads(res.read().decode('utf-8'))
    assert data['accepted'] == True
    print('[PASS] POST /v1/context (merchant):', data)

    # 5. Test Stale Version handling
    cat_stale = dict(cat_payload)
    cat_stale['version'] = 1
    req = urlrequest.Request(f'{base_url}/v1/context', data=json.dumps(cat_stale).encode('utf-8'), headers={'Content-Type': 'application/json'})
    try:
        urlrequest.urlopen(req)
    except urlrequest.HTTPError as e:
        data = json.loads(e.read().decode('utf-8'))
        assert data['accepted'] == False
        assert data['reason'] == 'stale_version'
        print('[PASS] POST /v1/context (stale version 409):', data)

    # 6. Test /v1/context (Push Trigger)
    trg_payload = {
        "scope": "trigger",
        "context_id": "trg_001",
        "version": 1,
        "payload": {
            "id": "trg_001",
            "scope": "merchant",
            "kind": "research_digest",
            "source": "external",
            "merchant_id": "m_001_drmeera",
            "payload": {"top_item_id": "d_001"},
            "urgency": 2,
            "suppression_key": "research:dentists:2026-W17"
        },
        "delivered_at": "2026-08-25T10:00:00Z"
    }
    req = urlrequest.Request(f'{base_url}/v1/context', data=json.dumps(trg_payload).encode('utf-8'), headers={'Content-Type': 'application/json'})
    res = urlrequest.urlopen(req)
    data = json.loads(res.read().decode('utf-8'))
    assert data['accepted'] == True
    print('[PASS] POST /v1/context (trigger):', data)

    # 7. Test /v1/tick
    tick_payload = {"now": "2026-08-25T10:30:00Z", "available_triggers": ["trg_001"]}
    req = urlrequest.Request(f'{base_url}/v1/tick', data=json.dumps(tick_payload).encode('utf-8'), headers={'Content-Type': 'application/json'})
    res = urlrequest.urlopen(req)
    data = json.loads(res.read().decode('utf-8'))
    assert 'actions' in data
    assert len(data['actions']) == 1
    print('[PASS] POST /v1/tick returned action:', data['actions'][0]['body'])

    # 8. Test Suppression Key Atomic Dedup (Second tick with same trigger should be suppressed)
    req = urlrequest.Request(f'{base_url}/v1/tick', data=json.dumps(tick_payload).encode('utf-8'), headers={'Content-Type': 'application/json'})
    res = urlrequest.urlopen(req)
    data = json.loads(res.read().decode('utf-8'))
    assert len(data['actions']) == 0
    print('[PASS] POST /v1/tick correctly suppressed duplicate trigger.')

    # 9. Test /v1/reply (Positive commitment)
    reply_payload = {
        "conversation_id": "conv_test_01",
        "merchant_id": "m_001_drmeera",
        "from_role": "merchant",
        "message": "Yes, send me the details",
        "received_at": "2026-08-25T10:45:00Z",
        "turn_number": 2
    }
    req = urlrequest.Request(f'{base_url}/v1/reply', data=json.dumps(reply_payload).encode('utf-8'), headers={'Content-Type': 'application/json'})
    res = urlrequest.urlopen(req)
    data = json.loads(res.read().decode('utf-8'))
    assert data['action'] == 'send'
    print('[PASS] POST /v1/reply (send):', data['body'])

    print('\nALL PHASE 1 BACKEND INTELLIGENCE TESTS PASSED PERFECTLY!')

if __name__ == '__main__':
    test_backend()
