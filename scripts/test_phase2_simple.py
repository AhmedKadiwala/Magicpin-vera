import sys
import os
sys.path.insert(0, '.')

from backend.app.engine.replies.classifier import classify_reply_intent
from backend.app.engine.replies.auto_reply import detect_auto_reply
from backend.app.engine.validation.voice_guard import validate_category_voice
from backend.app.engine.quality.critic import evaluate_message_quality
from backend.app.engine.quality.improver import improve_message

def main():
    print('=== PHASE 2 VALIDATION ===')
    
    # Test 1: Reply Classifier
    intent, _, _ = classify_reply_intent('Yes, send me the details', 2)
    assert intent == 'commitment'
    print('[PASS] Reply Classifier: Commitment detected')
    
    intent, _, _ = classify_reply_intent('Stop messaging me', 2)
    assert intent == 'stop'
    print('[PASS] Reply Classifier: Stop detected')
    
    # Test 2: Auto-Reply Detector
    is_auto, _ = detect_auto_reply('Thank you for contacting us')
    assert is_auto
    print('[PASS] Auto-Reply Detector: Canned signature detected')
    
    # Test 3: Voice Guard
    valid, violations = validate_category_voice('We can cure your cavities', 'dentists')
    assert not valid
    print('[PASS] Voice Guard: Taboo detected')
    
    valid, _ = validate_category_voice('Dr. Meera, we have fluoride option', 'dentists')
    assert valid
    print('[PASS] Voice Guard: Valid message passed')
    
    # Test 4: Quality Critic
    msg = 'Dr. Meera, JIDA Oct: 38% better retention. Want me to draft?'
    rubric = evaluate_message_quality(msg, 'dentists', 'Meera', 'research_digest')
    assert rubric.overall_score >= 7.0
    print(f'[PASS] Quality Critic: Scored {rubric.overall_score}')
    
    # Test 5: Message Improver
    improved = improve_message('Meera, we have a fluoride option', rubric, 'Meera', 'dentists')
    assert 'Dr.' in improved
    print('[PASS] Message Improver: Dr. prefix added')
    
    print('\\n=== ALL PHASE 2 COMPONENTS WORKING ===')

if __name__ == '__main__':
    main()
