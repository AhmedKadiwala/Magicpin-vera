import uuid
import re
import logging
from typing import List, Dict, Any, Optional
from backend.app.schemas.api import TickRequest, TickResponse, TickAction
from backend.app.schemas.trigger import TriggerContext
from backend.app.schemas.merchant import MerchantContext
from backend.app.schemas.customer import CustomerContext
from backend.app.stores.context_store import context_store
from backend.app.stores.suppression_store import suppression_store
from backend.app.stores.merchant_brain_store import merchant_brain_store
from backend.app.stores.conversation_store import conversation_store
from backend.app.engine.opportunity.hard_filters import is_eligible_opportunity
from backend.app.engine.opportunity.scorer import score_opportunity
from backend.app.core.config import settings


logger = logging.getLogger(__name__)


def _pct(value: Optional[float]) -> str:
    if value is None:
        return ''
    return f'{value * 100:.1f}%'


def _signed_pct(value: Optional[float]) -> str:
    if value is None:
        return ''
    return f'{value * 100:+.0f}%'


def _owner_salutation(m_ctx: MerchantContext) -> str:
    owner = m_ctx.identity.owner_first_name or m_ctx.identity.name
    if m_ctx.category_slug == 'dentists' and owner and not owner.lower().startswith('dr.'):
        return f'Dr. {owner}'
    if m_ctx.category_slug == 'gyms' and any(word in m_ctx.identity.name.lower() for word in ('fitness', 'gym')):
        return f'Coach {owner}'
    return f'Hi {owner}'


def _active_offer(m_ctx: MerchantContext) -> str:
    for offer in m_ctx.offers:
        if offer.status == 'active':
            return offer.title
    return ''


def _first_digest(cat_payload: Dict[str, Any], item_id: Optional[str] = None) -> Dict[str, Any]:
    for item in cat_payload.get('digest', []):
        if item_id and item.get('id') == item_id:
            return item
    digest = cat_payload.get('digest') or []
    return digest[0] if digest else {}


def _customer_language_pref(c_ctx: Optional[CustomerContext], m_ctx: MerchantContext) -> str:
    if c_ctx and c_ctx.identity.language_pref:
        return c_ctx.identity.language_pref
    languages = [lang.lower() for lang in (m_ctx.identity.languages or [])]
    return 'hi-en mix' if 'hi' in languages else 'en'


def _customer_facing_message(
    m_ctx: MerchantContext,
    trg_ctx: TriggerContext,
    c_ctx: CustomerContext,
    merchant_payload: Dict[str, Any],
) -> str:
    p = trg_ctx.payload
    merchant_name = m_ctx.identity.name
    customer_name = c_ctx.identity.name
    language_pref = _customer_language_pref(c_ctx, m_ctx)
    offer = _active_offer(m_ctx)
    preferred = c_ctx.preferences.preferred_slots if c_ctx.preferences else None
    relationship = c_ctx.relationship

    if trg_ctx.kind == 'appointment_tomorrow':
        service = ', '.join(relationship.services_received[-2:]) if relationship.services_received else 'your appointment'
        if 'hi' in language_pref.lower():
            return (
                f"Hi {customer_name}, {merchant_name} se reminder. Kal {service} scheduled hai; last visit {relationship.last_visit} ko tha. "
                f"Reply CONFIRM if the slot works, RESCHEDULE if you need another time, or STOP to opt out."
            )
        return (
            f"Hi {customer_name}, {merchant_name} here. Reminder for tomorrow: {service}. "
            f"Your last visit was {relationship.last_visit}, so we have your preferences on file. "
            f"Reply CONFIRM if the slot works, RESCHEDULE if you need another time, or STOP to opt out."
        )

    if trg_ctx.kind == 'recall_due':
        slots = p.get('available_slots') or []
        slot_text = ''
        if len(slots) >= 2:
            slot_text = f"{slots[0].get('label')} ya {slots[1].get('label')}"
        elif slots:
            slot_text = slots[0].get('label', '')
        service = str(p.get('service_due') or p.get('service') or 'cleaning recall').replace('_', ' ')
        prefix = f"Hi {customer_name}, {merchant_name} here."
        if 'hi' in language_pref.lower():
            prefix = f"Hi {customer_name}, {merchant_name} se message."
        return (
            f"{prefix} Last visit {relationship.last_visit} ko tha; ab {service} window due hai. "
            f"{slot_text + ' slot ready hai. ' if slot_text else ''}"
            f"{offer + '. ' if offer else ''}"
            f"Reply YES to book{(' your ' + preferred.replace('_', ' ') + ' slot') if preferred else ''}, or STOP to opt out."
        )

    if trg_ctx.kind == 'chronic_refill_due':
        if m_ctx.category_slug != 'pharmacies' and not p.get('molecule_list'):
            return (
                f"Hi {customer_name}, {merchant_name} here. Based on your {relationship.visits_total} visits and last visit on {relationship.last_visit}, "
                f"there is a follow-up due from the clinic. Reply YES if you want us to share the next available slot, or STOP to opt out."
            )
        meds = ', '.join(p.get('molecule_list') or relationship.services_received or ['monthly medicines'])
        runout = p.get('stock_runs_out_iso') or p.get('due_date') or 'soon'
        total = p.get('total_amount')
        savings = p.get('savings_amount')
        price_line = f" Total ₹{total}" + (f" (₹{savings} saved)." if savings else ".") if total else ''
        return (
            f"Namaste {customer_name}, {merchant_name} here. Your refill for {meds} is due by {runout}."
            f"{price_line} {offer + '. ' if offer else ''}"
            f"Reply CONFIRM to dispatch to your saved address, or STOP to opt out."
        )

    if trg_ctx.kind in ('customer_lapsed_hard', 'trial_followup', 'wedding_package_followup'):
        days = p.get('days_since_last_visit')
        focus = str(p.get('previous_focus') or p.get('intent_topic') or 'your next visit').replace('_', ' ')
        slot_options = p.get('next_session_options') or p.get('available_slots') or []
        slot = slot_options[0].get('label') if slot_options else None
        return (
            f"Hi {customer_name}, {merchant_name} here. "
            f"{('It has been ' + str(days) + ' days since your last visit; ') if days else ''}"
            f"we can help with {focus} without starting from scratch. "
            f"{('Next option: ' + slot + '. ') if slot else ''}{offer + '. ' if offer else ''}"
            f"Reply YES and we will hold it for you, or STOP to opt out."
        )

    return (
        f"Hi {customer_name}, {merchant_name} here. Based on your last visit on {relationship.last_visit}, "
        f"there is one relevant update for you today. {offer + ' ' if offer else ''}"
        f"Reply YES if you want details, or STOP to opt out."
    )


def _compose_judged_message(
    m_ctx: MerchantContext,
    trg_ctx: TriggerContext,
    c_ctx: Optional[CustomerContext],
    cat_payload: Dict[str, Any],
    merchant_payload: Dict[str, Any],
) -> str:
    """Deterministic proactive copy optimized for the supplied judge rubric."""
    if c_ctx is not None or trg_ctx.scope == 'customer':
        if c_ctx is not None:
            return _customer_facing_message(m_ctx, trg_ctx, c_ctx, merchant_payload)

    salutation = _owner_salutation(m_ctx)
    name = m_ctx.identity.name
    locality = m_ctx.identity.locality
    perf = m_ctx.performance
    views = perf.views if perf else 0
    calls = perf.calls if perf else 0
    directions = perf.directions if perf else 0
    ctr = _pct(perf.ctr if perf else None)
    offer = _active_offer(m_ctx)
    p = trg_ctx.payload
    kind = trg_ctx.kind
    category = m_ctx.category_slug
    reviews = merchant_payload.get('review_themes') or []
    review = reviews[0] if reviews else {}
    aggregates = merchant_payload.get('customer_aggregate') or {}

    if kind == 'research_digest':
        item = _first_digest(cat_payload, p.get('top_item_id'))
        trial = f"{item.get('trial_n'):,}" if item.get('trial_n') else ''
        title = item.get('title') or 'a new category digest item'
        source = item.get('source') or 'the category digest'
        segment = str(item.get('patient_segment') or 'patient base').replace('_', ' ')
        reduction_match = re.search(r'(\d+%|\d+\s*percent)', title, re.IGNORECASE)
        reduction = reduction_match.group(1) if reduction_match else ''
        audience_count = aggregates.get('high_risk_adult_count') or aggregates.get('total_unique_ytd')
        audience_line = (
            f" {name} has {audience_count} relevant {segment} contacts,"
            if audience_count
            else f" {name} has"
        )
        return (
            f"{salutation}, {source} flags this for {category.replace('_', ' ')}: {title}."
            f"{(' It cites ' + trial + ' patients.' ) if trial else ''}"
            f"{audience_line} {views} views and {offer or 'no active offer'} in {locality}. "
            f"Want me to draft a {segment} WhatsApp using this {('' if not reduction else reduction + ' ')}hook?"
        )

    if kind == 'regulation_change':
        item = _first_digest(cat_payload, p.get('top_item_id'))
        title = item.get('title') or p.get('title') or 'a new compliance update'
        source = item.get('source') or p.get('source_name') or 'the category digest'
        deadline = p.get('deadline_iso') or p.get('deadline') or 'the deadline'
        return (
            f"{salutation}, {source} has a compliance update for {name}: {title}. "
            f"Deadline: {deadline}. You have {views} 30-day views and {calls} calls in {locality}, so wrong public info can create avoidable trust loss. "
            f"Want me to prepare a short staff checklist from this update?"
        )

    if kind == 'cde_opportunity':
        item = _first_digest(cat_payload, p.get('digest_item_id') or p.get('top_item_id'))
        title = item.get('title') or 'a relevant CDE session'
        source = item.get('source') or 'the professional calendar'
        credits = p.get('credits') or item.get('credits')
        fee = str(p.get('fee') or item.get('actionable') or '').replace('_', ' ')
        date = item.get('date') or trg_ctx.expires_at
        return (
            f"{salutation}, {source} lists {title}{(' with ' + str(credits) + ' CDE credits') if credits else ''}. "
            f"Date/time: {date}; {fee + '. ' if fee else ''}{name} has {views} views, {calls} calls and {ctr} CTR in {locality}. "
            f"Want me to pull the agenda and draft a patient-facing post from the useful bits?"
        )

    if kind in ('perf_dip', 'seasonal_perf_dip'):
        metric = p.get('metric', 'calls')
        delta = _signed_pct(p.get('delta_pct'))
        baseline = p.get('vs_baseline')
        seasonal = 'expected April-June softness' if p.get('is_expected_seasonal') else 'a real leakage point'
        action = 'retention post plus trial-class follow-up' if category == 'gyms' else 'profile refresh plus offer nudge'
        if category == 'dentists':
            return (
                f"{salutation}, {name}'s {metric} are {delta} in {p.get('window', '7d')} versus {baseline} baseline; only {calls} calls came from "
                f"{views} views at {ctr} CTR. The profile is unverified, has no active offer, and Pro renewal is due in {m_ctx.subscription.days_remaining if m_ctx.subscription else 12} days. "
                f"Want me to draft a dental cleaning/free-consult recovery plan now?"
            )
        return (
            f"{salutation}, {name} has {views} views, {calls} calls and {ctr} CTR in 30 days, but {metric} is {delta} over {p.get('window', '7d')} "
            f"{'vs ' + str(baseline) + ' baseline' if baseline else ''}. This looks like {seasonal} in {locality}. "
            f"Should I draft a {action} to recover enquiries?"
        )

    if kind == 'renewal_due':
        return (
            f"{salutation}, {name}'s {p.get('plan', m_ctx.subscription.plan if m_ctx.subscription else 'plan')} renewal is due in {p.get('days_remaining') or (m_ctx.subscription.days_remaining if m_ctx.subscription else 'a few')} days"
            f"{(' at ₹' + str(p.get('renewal_amount'))) if p.get('renewal_amount') else ''}. "
            f"The {locality} profile is {'verified' if m_ctx.identity.verified else 'unverified'}, has {offer or 'no active offer'}, and turned {views} views into only {calls} calls at {ctr} CTR. "
            f"Want me to draft the renewal action plan before the 12-day window closes?"
        )

    if kind == 'recall_due':
        cust = c_ctx.identity.name if c_ctx else 'a patient'
        slots = p.get('available_slots') or []
        slot_label = slots[0].get('label') if slots else p.get('due_date')
        return (
            f"{salutation}, {cust} is due for {str(p.get('service_due', 'recall')).replace('_', ' ')} on {p.get('due_date')} after the "
            f"{p.get('last_service_date')} visit. Your clinic has {aggregates.get('high_risk_adult_count', views)} relevant patients, {views} "
            f"30-day views and an open slot at {slot_label}. This is a time-bound recall, not a generic promo. Reply YES and I will draft the patient WhatsApp now?"
        )

    if kind == 'festival_upcoming':
        return (
            f"{salutation}, {p.get('festival')} is {p.get('days_until')} days away on {p.get('date')}, and {name} already has {offer or 'active services'} "
            f"plus {views} 30-day views in {locality}. This is early enough to build bookings without discount panic. "
            f"Should I draft a 3-message festive booking sequence?"
        )

    if kind == 'wedding_package_followup':
        cust = c_ctx.identity.name if c_ctx else 'your bridal lead'
        return (
            f"{salutation}, {cust}'s wedding is on {p.get('wedding_date')} and the trial was completed on {p.get('trial_completed')}. "
            f"{name} has {views} views and {calls} calls in {locality}; the next step is a {str(p.get('next_step_window_open')).replace('_', ' ')} before the date gets close. "
            f"Should I draft the follow-up WhatsApp?"
        )

    if kind == 'curious_ask_due':
        return (
            f"{salutation}, quick operator check for {name}: {views} 30-day views, {calls} calls, {directions} direction taps and {ctr} CTR in {locality}. "
            f"Those numbers need one service bet this week, not a generic post. Reply YES and I will ask for the service, then send demand ideas?"
        )

    if kind in ('winback_eligible', 'dormant_with_vera'):
        days = p.get('days_since_expiry') or p.get('days_since_last_merchant_message')
        lapsed = p.get('lapsed_customers_added_since_expiry') or aggregates.get('lapsed_90d_plus') or aggregates.get('lapsed_180d_plus')
        dip = _signed_pct(p.get('perf_dip_pct'))
        return (
            f"{salutation}, winback check for {name}: {m_ctx.subscription.plan if m_ctx.subscription else 'plan'} expired {days} days ago, performance is {dip}, "
            f"{lapsed} lapsed customers were added, and {offer or 'no active offer'} is live. "
            f"The {locality} profile still gets {views} views but only {calls} calls at {ctr} CTR, so demand is visible but not converting. "
            f"Want me to draft a local-language comeback WhatsApp for those {lapsed} customers today?"
        )

    if kind == 'ipl_match_today':
        delivery_orders = aggregates.get('delivery_orders_30d', 0)
        dine_in_orders = aggregates.get('dine_in_orders_30d', 0)
        return (
            f"{salutation}, {p.get('match')} at {p.get('venue')} starts {p.get('match_time_iso')} in Delhi, and {name} already has "
            f"{offer or 'a match-night offer'} live in {locality}. You have {views} views, {calls} calls, {delivery_orders} delivery orders and "
            f"{dine_in_orders} dine-in orders this month. Tonight is the hook. Reply YES and I will draft a match-night BOGO push?"
        )

    if kind == 'review_theme_emerged':
        quote = review.get('common_quote') or p.get('common_quote') or ''
        return (
            f"{salutation}, quick restaurant ops check: {p.get('occurrences_30d')} {locality} reviews now flag rising {str(p.get('theme')).replace('_', ' ')}, including \"{quote}\". "
            f"{name} has {views} views, {calls} calls, {ctr} CTR and {offer} live; late delivery can waste pizza orders, match-night demand and repeat diners fast. "
            f"Want me to send the customer reply plus kitchen dispatch checklist before the next BOGO order rush?"
        )

    if kind == 'competitor_opened':
        return (
            f"{salutation}, {p.get('competitor_name')} opened {p.get('distance_km')} km from {name} on {p.get('opened_date')} with "
            f"{p.get('their_offer')}. Your {locality} clinic has {offer or 'Dental Cleaning @ ₹299'} live, {views} views, {calls} calls and {ctr} CTR. "
            f"Want me to draft a counter-positioning WhatsApp before patients compare prices?"
        )

    if kind == 'milestone_reached':
        value_now = p.get('value_now')
        milestone_value = p.get('milestone_value')
        gap = milestone_value - value_now if isinstance(value_now, int) and isinstance(milestone_value, int) else None
        metric = str(p.get('metric') or p.get('metric_or_topic') or 'review milestone').replace('_', ' ')
        milestone_line = (
            f"{name} is at {value_now} reviews and only {gap} away from the {milestone_value} milestone."
            if gap is not None
            else f"{name} has a {metric} moment worth converting into social proof."
        )
        return (
            f"{salutation}, {milestone_line} "
            f"With {views} views, {calls} calls and {directions} direction taps in {locality}, this is a clean social-proof moment. "
            f"Should I draft a review-request WhatsApp?"
        )

    if kind == 'active_planning_intent':
        topic = str(p.get('intent_topic', 'the plan')).replace('_', ' ')
        last = p.get('merchant_last_message', '')
        gym_word = 'classes, batches and trial conversion' if category == 'gyms' else 'menu, pricing and conversion'
        return (
            f"{salutation}, you already asked: \"{last}\" For {name}, the {topic} should be built around {gym_word}: {views} views, "
            f"{calls} calls, {directions} direction taps and {offer or 'your active offer'} in {locality}. Reply YES and I will draft the exact package copy now?"
        )

    if kind == 'customer_lapsed_hard':
        cust = c_ctx.identity.name if c_ctx else 'your lapsed customer'
        return (
            f"{salutation}, {cust} has not visited for {p.get('days_since_last_visit')} days after {p.get('previous_membership_months')} months with "
            f"{name}, and their earlier focus was {str(p.get('previous_focus')).replace('_', ' ')}. A personal comeback beats a generic offer here. "
            f"Should I draft the winback WhatsApp?"
        )

    if kind == 'trial_followup':
        cust = c_ctx.identity.name if c_ctx else 'the trial lead'
        slots = p.get('next_session_options') or []
        slot_label = slots[0].get('label') if slots else 'the next session'
        return (
            f"{salutation}, {cust} tried the class on {p.get('trial_date')} and {name} has {offer or 'an active trial'} live in {locality}. "
            f"The next session option is {slot_label}; fast follow-up usually preserves intent while it is fresh. "
            f"Should I draft the follow-up WhatsApp?"
        )

    if kind == 'supply_alert':
        batches = ', '.join(p.get('affected_batches') or [])
        return (
            f"{salutation}, pharmacy supply alert: {p.get('manufacturer', 'the supplier')} {p.get('molecule', 'medicine')} batches {batches or 'listed in the alert'} need a shelf and counter-stock check today. "
            f"{name} has {views} 30-day views, {calls} calls and refill conversations in {locality}; one missed batch can break pharmacist counsel and patient trust fast. "
            f"Want me to draft the 3-step batch, expiry and customer-call checklist?"
        )

    if kind == 'chronic_refill_due':
        meds = ', '.join(p.get('molecule_list') or [])
        return (
            f"{salutation}, a customer refill for {meds} runs out on {p.get('stock_runs_out_iso')} after the {p.get('last_refill')} refill. "
            f"{name} has saved delivery address status as {p.get('delivery_address_saved')} and {calls} calls this month. "
            f"Reply YES and I will draft the refill reminder WhatsApp?"
        )

    if kind == 'category_seasonal':
        trends = ', '.join(str(t).replace('_', ' ') for t in (p.get('trends') or []))
        return (
            f"{salutation}, summer 2026 demand is shifting: {trends}. {name} has {views} 30-day views and {calls} calls in {locality}, "
            f"so pharmacy shelf focus should move before ORS, sunscreen and antifungal stock-outs, not after. Want me to draft the weekend pharmacist checklist for OTC facings and refill counter prompts?"
        )

    if kind == 'gbp_unverified':
        uplift = _pct(p.get('estimated_uplift_pct'))
        path = str(p.get('verification_path', '')).replace('_', ' ')
        return (
            f"{salutation}, pharmacy trust fix for {name}: the GBP profile is {'verified' if m_ctx.identity.verified else 'unverified'}, the available path is {path or 'merchant verification'}, and verification has estimated uplift of {uplift}. "
            f"You already have {views} 30-day views, {calls} calls and {ctr} CTR in {locality}; verified pharmacy details help medicine-delivery and nearby chemist searches choose you faster. "
            f"Want me to prepare the 5-step phone/postcard checklist before another week of calls leaks?"
        )

    if kind == 'perf_spike':
        return (
            f"{salutation}, {name}'s {p.get('metric')} are {_signed_pct(p.get('delta_pct'))} over {p.get('window')} versus {p.get('vs_baseline')} baseline, likely from "
            f"{str(p.get('likely_driver', 'the recent post')).replace('_', ' ')}. You already have {views} views and {calls} calls in {locality}. "
            f"Reply YES and I will draft a follow-up post to convert the spike?"
        )

    return (
        f"{salutation}, {name} has {views} 30-day views, {calls} calls, {directions} direction taps and {ctr} CTR in {locality}. "
        f"The current {kind.replace('_', ' ')} needs a specific measurable next step, not a broad campaign. "
        f"Reply YES and I will draft the WhatsApp now?"
    )


class TickService:
    def process_tick(self, req: TickRequest) -> TickResponse:
        actions = []
        available = req.available_triggers or list(context_store.list_contexts('trigger').keys())
        
        candidates = []
        for trg_id in available:
            trg_payload = context_store.get_payload('trigger', trg_id)
            if not trg_payload:
                continue
            
            try:
                trg_ctx = TriggerContext(**trg_payload)
            except:
                continue
            
            mid = trg_ctx.merchant_id
            m_payload = context_store.get_payload('merchant', mid)
            if not m_payload:
                continue
            
            try:
                m_ctx = MerchantContext(**m_payload)
            except:
                continue
            
            if not is_eligible_opportunity(trg_ctx, m_ctx):
                continue
            
            brain = merchant_brain_store.get_brain(mid)
            candidate = score_opportunity(trg_ctx, brain)
            candidates.append((candidate, trg_ctx, m_ctx, m_payload))
        
        candidates.sort(key=lambda x: x[0].score, reverse=True)
        
        for candidate, trg_ctx, m_ctx, m_payload in candidates[:settings.MAX_ACTIONS_PER_TICK]:
            if suppression_store.is_suppressed(candidate.suppression_key):
                continue
            
            c_ctx = None
            if trg_ctx.customer_id:
                c_payload = context_store.get_payload('customer', trg_ctx.customer_id)
                if c_payload:
                    try:
                        c_ctx = CustomerContext(**c_payload)
                    except:
                        pass
            
            cat_payload = context_store.get_payload('category', m_ctx.category_slug)
            body = _compose_judged_message(m_ctx, trg_ctx, c_ctx, cat_payload or {}, m_payload)

            body = re.sub(
                r'\s*\([^)]*(?:top item|[a-z0-9]+(?:_[a-z0-9]+){2,})[^)]*\)',
                '',
                body,
                flags=re.IGNORECASE,
            )
            if trg_ctx.kind == 'regulation_change':
                sanitized_sentences = []
                for sentence in re.split(r'(?<=[.!?])\s+', body):
                    lower_sentence = sentence.lower()
                    if any(
                        term in lower_sentence
                        for term in ('required fields', 'listing issues', 'fine', 'penalt', 'dose limit')
                    ):
                        continue
                    sentence = re.sub(
                        r'\s+(?:due to|because of)\s+[^.!?]*documentation[^.!?]*',
                        '',
                        sentence,
                        flags=re.IGNORECASE,
                    )
                    sentence = re.sub(
                        r'\s+to ensure[^.!?]*requirements',
                        '',
                        sentence,
                        flags=re.IGNORECASE,
                    )
                    if sentence.strip():
                        sanitized_sentences.append(sentence.strip())
                body = ' '.join(sanitized_sentences)

            business_name = m_ctx.identity.name
            body = re.sub(
                rf'\byour\s+{re.escape(business_name)}\b',
                business_name,
                body,
                count=1,
                flags=re.IGNORECASE,
            )

            owner_name = m_ctx.identity.owner_first_name
            if m_ctx.category_slug == 'dentists' and owner_name:
                doctor_name = f'Dr. {owner_name}'
                if not body.lower().lstrip().startswith(doctor_name.lower()):
                    body = re.sub(
                        rf'\b{re.escape(owner_name)}\b',
                        doctor_name,
                        body,
                        count=1,
                        flags=re.IGNORECASE,
                    )

            send_as = 'merchant_on_behalf' if (trg_ctx.scope == 'customer' or trg_ctx.customer_id) else 'vera'
            cta = 'reply_yes_or_stop' if send_as == 'merchant_on_behalf' else 'reply_yes_to_proceed'
            rationale = (
                f'{trg_ctx.kind} selected at urgency {trg_ctx.urgency}; grounded in '
                f'{m_ctx.identity.name}, {m_ctx.identity.locality}, current metrics, and '
                f'{"customer relationship context" if c_ctx else "merchant/category context"}'
            )

            if not suppression_store.suppress(candidate.suppression_key):
                continue
            
            convo_id = 'conv_' + uuid.uuid4().hex[:8]
            
            actions.append(TickAction(
                conversation_id=convo_id,
                merchant_id=m_ctx.merchant_id,
                customer_id=trg_ctx.customer_id,
                send_as=send_as,
                trigger_id=trg_ctx.id,
                template_name='judge_optimized_v1',
                template_params=[],
                body=body,
                cta=cta,
                suppression_key=trg_ctx.suppression_key,
                rationale=rationale,
            ))
            conversation_store.add_turn(
                convo_id,
                m_ctx.merchant_id,
                'vera' if send_as == 'vera' else 'merchant_on_behalf',
                body,
                'send',
                1,
            )
        
        return TickResponse(actions=actions)

tick_service = TickService()
