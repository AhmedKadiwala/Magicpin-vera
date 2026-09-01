import sys
import os
import time
import threading
import json
from urllib import request as urlrequest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from backend.app.server import run_server
from backend.app.engine.replies.classifier import classify_reply_intent
from backend.app.engine.replies.auto_reply import detect_auto_reply
from backend.app.engine.validation.voice_guard import validate_category_voice
from backend.app.engine.quality.critic import evaluate_message_quality
from backend.app.engine.quality.improver import improve_message

def test_reply_classifier():
    print('\n=== TESTING REPLY CLASSIFIER ===')
    
    intent, reason, conf = classify_reply_intent('Stop messaging me this is spam', 2)
    assert intent == 'stop', f'Expected stop, got {intent}'
    print(f'[PASS] Stop/Hostile detected: {reason}')
    
    intent, reason, conf = classify_reply_intent('I am busy right now, call me later', 2)
    assert intent == 'delay', f'Expected delay, got {intent}'
    print(f'[PASS] Delay detected: {reason}')
    
    intent, reason, conf = classify_reply_intent('Yes, send me the details', 2)
    assert intent == 'commitment', f'Expected commitment, got {intent}'
    print(f'[PASS] Commitment detected: {reason}')
    
    intent, reason, conf = classify_reply_intent('What do you mean by this?', 2)
    assert intent == 'inquiry', f'Expected inquiry, got {intent}'
    print(f'[PASS] Inquiry detected: {reason}')

def test_auto_reply_detector():
    print('\n=== TESTING AUTO-REPLY DETECTOR ===')
    
    is_auto, reason = detect_auto_reply('Thank you for contacting us. Our team will respond shortly.')
    assert is_auto, f'Expected auto-reply, got False'
    print(f'[PASS] Auto-reply signature detected: {reason}')
    
    is_auto, reason = detect_auto_reply('Out of office, returning next week.')
    assert is_auto, f'Expected auto-reply, got False'
    print(f'[PASS] Out of office detected: {reason}')
    
    is_auto, reason = detect_auto_reply('Sounds good, let me review your offer.')
    assert not is_auto, f'Expected False, got auto-reply'
    print(f'[PASS] Normal message not flagged as auto-reply')

def test_voice_guard():
    print('\n=== TESTING VOICE GUARD ===')
    
    valid, violations = validate_category_voice('We can guarantee to cure your cavities', 'dentists')
    assert not valid, f'Expected violation, got valid'
    assert 'cure' in violations, f'Expected cure violation'
    print(f'[PASS] Dentist taboo "cure" detected')
    
    valid, violations = validate_category_voice('Dr. Meera, we have a fluoride recall option', 'dentists')
    assert valid, f'Expected valid message, got violations: {violations}'
    print(f'[PASS] Valid dentist message passed')
    
    valid, violations = validate_category_voice('Permanent cheap hair color treatment', 'salons')
    assert not valid, f'Expected violations'
    print(f'[PASS] Salon taboos detected: {violations}')

def test_quality_critic():
    print('\n=== TESTING QUALITY CRITIC ===')
    
    msg = 'Dr. Meera, JIDA Oct issue landed: 3-mo fluoride recall cuts caries 38%. Want me to draft a patient recall message?'
    rubric = evaluate_message_quality(msg, 'dentists', 'Meera', 'research_digest')
    assert rubric.overall_score >= 7.0, f'Expected score >= 7.0, got {rubric.overall_score}'
    print(f'[PASS] High quality message scored {rubric.overall_score}')
    
    msg = 'We have a nice opportunity for you'
    rubric = evaluate_message_quality(msg, 'dentists', 'Meera', 'generic')
    print(f'[INFO] Low quality message score: {rubric.overall_score}, needs_improvement: {rubric.needs_improvement}')
    print(f'[PASS] Quality critic evaluated low-quality message')

def test_message_improver():
    print('\n=== TESTING MESSAGE IMPROVER ===')
    
    msg = 'Meera, we have a fluoride recall option'
    rubric = evaluate_message_quality(msg, 'dentists', 'Meera', 'generic')
    improved = improve_message(msg, rubric, 'Meera', 'dentists')
    assert 'Dr.' in improved, f'Expected Dr. prefix, got: {improved}'
    print(f'[PASS] Dr. prefix added: {improved}')
    
    msg = 'We have a new offer'
    rubric = evaluate_message_quality(msg, 'generic', 'John', 'generic')
    improved = improve_message(msg, rubric, 'John', 'generic')
    assert '?' in improved, f'Expected CTA question mark'
    print(f'[PASS] CTA added: {improved}')

def test_full_reply_flow():
    print('\n=== TESTING FULL REPLY FLOW ===')
    port = 8090
    server_thread = threading.Thread(target=run_server, kwargs={'host': '127.0.0.1', 'port': port}, daemon=True)
    server_thread.start()
    time.sleep(0.5)
    
    base_url = f'http://127.0.0.1:{port}'
    
    cat_payload = {
        "scope": "category",
        "context_id": "dentists",
        "version": 1,
        "payload": {
            "slug": "dentists",
            "voice": {"tone": "peer_clinical", "vocab_allowed": ["fluoride"], "taboos": ["cure"]},
            "peer_stats": {"avg_rating": 4.4, "avg_reviews": 62, "avg_ctr": 0.030},
            "digest": [{"id": "d_001", "kind": "research", "title": "3-mo fluoride recall cuts caries 38%", "source": "JIDA Oct", "summary": "Fluoride recall"}]
        },
        "delivered_at": "2026-08-25T10:00:00Z"
    }
    req = urlrequest.Request(f'{base_url}/v1/context', data=json.dumps(cat_payload).encode('utf-8'), headers={'Content-Type': 'application/json'})
    urlrequest.urlopen(req)
    
    m_payload = {
        "scope": "merchant",
        "context_id": "m_001_drmeera",
        "version": 1,
        "payload": {
            "merchant_id": "m_001_drmeera",
            "category_slug": "dentists",
            "identity": {"name": "Dr. Meera's Dental Clinic", "city": "Delhi", "locality": "Lajpat Nagar", "owner_first_name": "Meera"},
            "performance": {"window_days": 30, "views": 2410, "calls": 18, "ctr": 0.021},
            "signals": []
        },
        "delivered_at": "2026-08-25T10:00:00Z"
    }
    req = urlrequest.Request(f'{base_url}/v1/context', data=json.dumps(m_payload).encode('utf-8'), headers={'Content-Type': 'application/json'})
    urlrequest.urlopen(req)
    
    print('Test 1: Positive commitment reply')
    reply_payload = {
        "conversation_id": "conv_phase2_01",
        "merchant_id": "m_001_drmeera",
        "from_role": "merchant",
        "message": "Yes sure, send me the details",
        "received_at": "2026-08-25T10:45:00Z",
        "turn_number": 2
    }
    req = urlrequest.Request(f'{base_url}/v1/reply', data=json.dumps(reply_payload).encode('utf-8'), headers={'Content-Type': 'application/json'})
    res = urlrequest.urlopen(req)
    data = json.loads(res.read().decode('utf-8'))
    assert data['action'] == 'send', f'Expected send action, got {data["action"]}'
    assert 'Dr.' in data['body'], f'Expected Dr. prefix in body'
    print(f'[PASS] Commitment reply sent with actionable next step')
    
    print('Test 2: Auto-reply detection')
    reply_payload = {
        "conversation_id": "conv_phase2_02",
        "merchant_id": "m_001_drmeera",
        "from_role": "merchant",
        "message": "Thank you for contacting us. Our team will respond shortly.",
        "received_at": "2026-08-25T10:50:00Z",
        "turn_number": 2
    }
    req = urlrequest.Request(f'{base_url}/v1/reply', data=json.dumps(reply_payload).encode('utf-8'), headers={'Content-Type': 'application/json'})
    res = urlrequest.urlopen(req)
    data = json.loads(res.read().decode('utf-8'))
    assert data['action'] == 'wait', f'Expected wait action for auto-reply, got {data["action"]}'
    assert data['wait_seconds'] == 1800, f'Expected 1800 wait seconds'
    print(f'[PASS] Auto-reply detected, waiting 30 minutes')
    
    print('Test 3: Hostile message handling')
    reply_payload = {
        "conversation_id": "conv_phase2_03",
        "merchant_id": "m_001_drmeera",
        "from_role": "merchant",
        "message": "Stop messaging me, this is spam",
        "received_at": "2026-08-25T11:00:00Z",
        "turn_number": 2
    }
    req = urlrequest.Request(f'{base_url}/v1/reply', data=json.dumps(reply_payload).encode('utf-8'), headers={'Content-Type': 'application/json'})
    res = urlrequest.urlopen(req)
    data = json.loads(res.read().decode('utf-8'))
    assert data['action'] == 'end', f'Expected end action, got {data["action"]}'
    print(f'[PASS] Hostile message ended conversation')
    
    print('Test 4: Delay request handling')
    reply_payload = {
        "conversation_id": "conv_phase2_04",
        "merchant_id": "m_001_drmeera",
        "from_role": "merchant",
        "message": "I am busy right now, call me back tomorrow",
        "received_at": "2026-08-25T11:05:00Z",
        "turn_number": 2
    }
    req = urlrequest.Request(f'{base_url}/v1/reply', data=json.dumps(reply_payload).encode('utf-8'), headers={'Content-Type': 'application/json'})
    res = urlrequest.urlopen(req)
    data = json.loads(res.read().decode('utf-8'))
    assert data['action'] == 'wait', f'Expected wait action, got {data["action"]}'
    assert data['wait_seconds'] == 3600, f'Expected 3600 wait seconds'
    print(f'[PASS] Delay detected, waiting 1 hour')

if __name__ == '__main__':
    test_reply_classifier()
    test_auto_reply_detector()
    test_voice_guard()
    test_quality_critic()
    test_message_improver()
    test_full_reply_flow()
    print('\n\nALL PHASE 2 TESTS PASSED PERFECTLY!')
