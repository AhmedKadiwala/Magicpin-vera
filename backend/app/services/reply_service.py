import json
import re

from backend.app.schemas.api import ReplyRequest, ReplyResponse
from backend.app.schemas.merchant import MerchantContext
from backend.app.stores.context_store import context_store
from backend.app.stores.conversation_store import conversation_store
from backend.app.engine.replies.classifier import classify_reply_intent
from backend.app.llm.client import llm, LLMRequestError

class ReplyService:
    def process_reply(self, req: ReplyRequest) -> ReplyResponse:
        m_payload = context_store.get_payload('merchant', req.merchant_id)
        merchant_ctx = None
        if m_payload:
            try:
                merchant_ctx = MerchantContext(**m_payload)
            except:
                pass

        conversation = conversation_store.get_conversation(req.conversation_id) or {}
        turns = conversation.get('turns', [])
        intent, intent_rationale, _ = classify_reply_intent(
            req.message, req.turn_number, turns
        )

        conversation_store.add_turn(req.conversation_id, req.merchant_id, req.from_role, req.message, 'processed', req.turn_number)

        # Safety and loop prevention are deterministic so an unavailable model can
        # never cause the bot to continue after an opt-out or automated response.
        if intent == 'stop':
            return ReplyResponse(action='end', rationale='Merchant opted out')
        if intent == 'auto_reply':
            return ReplyResponse(action='end', rationale='Detected automated response')

        if intent == 'delay':
            message_lower = req.message.lower()
            if 'next week' in message_lower:
                wait_seconds = 7 * 24 * 60 * 60
            elif 'tomorrow' in message_lower:
                wait_seconds = 24 * 60 * 60
            else:
                wait_seconds = 60 * 60
            return ReplyResponse(
                action='wait',
                wait_seconds=wait_seconds,
                rationale=intent_rationale,
            )

        merchant_prompt_context = None
        if merchant_ctx:
            merchant_prompt_context = {
                'merchant_id': merchant_ctx.merchant_id,
                'category_slug': merchant_ctx.category_slug,
                'identity': merchant_ctx.identity.model_dump(mode='json'),
                'recent_conversation': [
                    turn.model_dump(mode='json', by_alias=True)
                    for turn in merchant_ctx.conversation_history[-3:]
                ],
            }

        prompt_context = {
            'merchant': merchant_prompt_context,
            'conversation_turns': turns,
            'incoming_message': req.message,
            'intent': intent,
            'intent_rationale': intent_rationale,
            'turn_number': req.turn_number,
        }
        system_prompt = (
            'You are Vera, magicpin\'s WhatsApp merchant growth assistant. Write only the message to send, '
            'using only the supplied facts. Do not return JSON, labels, analysis, or quotation marks. '
            'After a commitment, switch to concrete action mode: state what is being prepared, sent, drafted, '
            'confirmed, or done next. Do not ask any question after a commitment.'
        )
        body = llm.call(
            system_prompt,
            json.dumps(prompt_context, ensure_ascii=False),
            max_tokens=180,
        )

        if intent == 'commitment':
            qualifying_phrases = ('would you', 'do you', 'can you tell', 'what if', 'how about')
            sentences = re.split(r'(?<=[.!?])\s+', body)
            action_sentences = [
                sentence.strip()
                for sentence in sentences
                if sentence.strip()
                and '?' not in sentence
                and not any(phrase in sentence.lower() for phrase in qualifying_phrases)
            ]
            body = ' '.join(action_sentences).strip()
            if not body:
                raise LLMRequestError('Commitment response contained only qualifying questions')
        cta = 'action_update' if intent == 'commitment' else 'open_ended'
        return ReplyResponse(
            action='send',
            body=body,
            cta=cta,
            rationale=intent_rationale,
        )

reply_service = ReplyService()
