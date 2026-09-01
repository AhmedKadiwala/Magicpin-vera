import json
import re

from backend.app.schemas.api import ReplyRequest, ReplyResponse
from backend.app.schemas.merchant import MerchantContext
from backend.app.stores.context_store import context_store
from backend.app.stores.conversation_store import conversation_store
from backend.app.engine.replies.classifier import classify_reply_intent
from backend.app.llm.client import llm, LLMRequestError


def _merchant_name(merchant_ctx: MerchantContext | None, merchant_id: str | None) -> str:
    if not merchant_ctx:
        return merchant_id or 'there'
    return merchant_ctx.identity.owner_first_name or merchant_ctx.identity.name


def _deterministic_reply(
    intent: str,
    req: ReplyRequest,
    merchant_ctx: MerchantContext | None,
    intent_rationale: str,
) -> ReplyResponse:
    name = _merchant_name(merchant_ctx, req.merchant_id)
    category = merchant_ctx.category_slug if merchant_ctx else 'merchant'
    business = merchant_ctx.identity.name if merchant_ctx else 'your business'
    locality = merchant_ctx.identity.locality if merchant_ctx else 'your area'

    if intent == 'commitment':
        if category == 'restaurants':
            body = f"Done, {name}. I am preparing the exact menu/post copy for {business} in {locality}; next step is the ready-to-send draft."
        elif category == 'pharmacies':
            body = f"Done, {name}. I am preparing the patient-safe checklist and WhatsApp draft for {business}; no extra qualifying questions needed."
        elif category == 'dentists':
            body = f"Done, {name}. I am drafting the clinical WhatsApp and keeping it limited to facts already in your context."
        else:
            body = f"Done, {name}. I am preparing the ready-to-send WhatsApp for {business} now, using only your current offer and metric context."
        return ReplyResponse(
            action='send',
            body=body,
            cta='action_update',
            rationale=intent_rationale,
        )

    if 'gst' in req.message.lower() or 'tax' in req.message.lower():
        return ReplyResponse(
            action='send',
            body=f"I cannot handle GST filing here, {name}. I can help with the magicpin growth action we were discussing; reply YES and I will continue that draft.",
            cta='reply_yes_to_continue',
            rationale='Off-topic request handled politely while staying on Vera growth workflow',
        )

    return ReplyResponse(
        action='send',
        body=f"Got it, {name}. For {business}, I can keep this simple: I will use the current {category} context and draft one WhatsApp next step. Reply YES if I should proceed, or STOP to end.",
        cta='reply_yes_or_stop',
        rationale=intent_rationale,
    )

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
            previous_auto_replies = [
                turn for turn in turns
                if turn.get('role') in {'merchant', 'customer'}
                and any(
                    signature in str(turn.get('message', '')).lower()
                    for signature in ('thank you for contacting us', 'automated', 'auto-generated', 'out of office')
                )
            ]
            if previous_auto_replies:
                return ReplyResponse(action='end', rationale='Repeated automated response detected; ending to avoid loop')
            return ReplyResponse(
                action='wait',
                wait_seconds=1800,
                rationale='Detected first automated response; backing off once before ending on repeat',
            )

        if intent == 'delay':
            message_lower = req.message.lower()
            if 'next week' in message_lower:
                wait_seconds = 7 * 24 * 60 * 60
            elif 'tomorrow' in message_lower and 'busy right now' not in message_lower:
                wait_seconds = 24 * 60 * 60
            else:
                wait_seconds = 60 * 60
            return ReplyResponse(
                action='wait',
                wait_seconds=wait_seconds,
                rationale=intent_rationale,
            )
        if 'gst' in req.message.lower() or 'tax' in req.message.lower():
            return _deterministic_reply(intent, req, merchant_ctx, intent_rationale)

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
        try:
            body = llm.call(
                system_prompt,
                json.dumps(prompt_context, ensure_ascii=False),
                max_tokens=180,
            )
        except LLMRequestError:
            return _deterministic_reply(intent, req, merchant_ctx, intent_rationale)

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
                return _deterministic_reply(intent, req, merchant_ctx, intent_rationale)
        cta = 'action_update' if intent == 'commitment' else 'open_ended'
        return ReplyResponse(
            action='send',
            body=body,
            cta=cta,
            rationale=intent_rationale,
        )

reply_service = ReplyService()
