from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    BaseDocTemplate,
    Frame,
    KeepTogether,
    PageBreak,
    PageTemplate,
    Paragraph,
    Spacer,
)


OUT = Path("output/pdf/vera_magicpin_interview_coach_detailed.pdf")


def p(text: str) -> str:
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace("\n", "<br/>")
    )


def make_styles():
    styles = getSampleStyleSheet()
    styles.add(
        ParagraphStyle(
            "CoverTitle",
            parent=styles["Title"],
            fontName="Helvetica-Bold",
            fontSize=25,
            leading=31,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#111827"),
            spaceAfter=18,
        )
    )
    styles.add(
        ParagraphStyle(
            "CoverSub",
            parent=styles["BodyText"],
            fontName="Helvetica",
            fontSize=11.5,
            leading=16,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#374151"),
            spaceAfter=9,
        )
    )
    styles.add(
        ParagraphStyle(
            "Section",
            parent=styles["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=17,
            leading=21,
            textColor=colors.HexColor("#0F172A"),
            spaceBefore=10,
            spaceAfter=8,
            keepWithNext=True,
        )
    )
    styles.add(
        ParagraphStyle(
            "Q",
            parent=styles["Heading2"],
            fontName="Helvetica-Bold",
            fontSize=11.7,
            leading=15,
            textColor=colors.HexColor("#111827"),
            spaceBefore=8,
            spaceAfter=5,
            keepWithNext=True,
        )
    )
    styles.add(
        ParagraphStyle(
            "Label",
            parent=styles["BodyText"],
            fontName="Helvetica-Bold",
            fontSize=9.4,
            leading=12,
            textColor=colors.HexColor("#7C2D12"),
            spaceBefore=5,
            spaceAfter=2,
        )
    )
    styles.add(
        ParagraphStyle(
            "Body",
            parent=styles["BodyText"],
            fontName="Helvetica",
            fontSize=9.3,
            leading=13,
            textColor=colors.HexColor("#1F2937"),
            spaceAfter=4,
        )
    )
    styles.add(
        ParagraphStyle(
            "Small",
            parent=styles["BodyText"],
            fontName="Helvetica",
            fontSize=8.5,
            leading=11,
            textColor=colors.HexColor("#4B5563"),
            spaceAfter=3,
        )
    )
    styles.add(
        ParagraphStyle(
            "Callout",
            parent=styles["BodyText"],
            fontName="Helvetica",
            fontSize=9.1,
            leading=12.5,
            leftIndent=8,
            rightIndent=8,
            borderColor=colors.HexColor("#F59E0B"),
            borderWidth=0.7,
            borderPadding=7,
            backColor=colors.HexColor("#FFF7ED"),
            textColor=colors.HexColor("#1F2937"),
            spaceBefore=5,
            spaceAfter=7,
        )
    )
    return styles


def footer(canvas, doc):
    canvas.saveState()
    width, _ = A4
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#6B7280"))
    canvas.drawString(0.65 * inch, 0.38 * inch, "Magicpin VERA Technical Interview Coach")
    canvas.drawRightString(width - 0.65 * inch, 0.38 * inch, f"Page {doc.page}")
    canvas.restoreState()


def add_para(story, styles, style_name, text):
    story.append(Paragraph(p(text), styles[style_name]))


def add_qa(story, styles, q):
    block = []
    block.append(Paragraph(p(f"Q{q['n']}. Interviewer asks: {q['ask']}"), styles["Q"]))
    block.append(Paragraph("What I should say:", styles["Label"]))
    for para in q["say"]:
        block.append(Paragraph(p(para), styles["Body"]))
    block.append(Paragraph("Understand it:", styles["Label"]))
    for para in q["understand"]:
        block.append(Paragraph(p(para), styles["Body"]))
    block.append(Paragraph("Where it exists in VERA:", styles["Label"]))
    block.append(Paragraph(p(q["where"]), styles["Small"]))
    block.append(Paragraph("Interviewer may push:", styles["Label"]))
    for para in q["push"]:
        block.append(Paragraph(p(para), styles["Body"]))
    block.append(Spacer(1, 8))
    story.append(KeepTogether(block))


def q(n, ask, say, understand, where, push):
    return {
        "n": n,
        "ask": ask,
        "say": say,
        "understand": understand,
        "where": where,
        "push": push,
    }


questions = [
    q(1, "Explain VERA in simple language.",
      ["VERA is a merchant growth assistant for magicpin. It behaves like a smart WhatsApp assistant that looks at merchant data and decides whether there is a useful reason to message the merchant.",
       "In my solution, VERA receives four kinds of context: category, merchant, trigger, and sometimes customer. Then /tick decides if there is a high-value proactive message. If the merchant replies, /reply decides whether to continue, wait, or end.",
       "The important idea is that this is not only a chat UI. It is a backend decision engine: store context, choose the best opportunity, write a grounded message, and handle the next reply safely."],
      ["Think of VERA as a junior growth manager who remembers each business, notices events, and says something only when there is a reason. If calls dropped, a renewal is due, a customer recall is due, or a festival is coming, VERA can turn that signal into a useful WhatsApp nudge."],
      "Routes live in backend/app/server.py. /tick is implemented in backend/app/services/tick_service.py. /reply is implemented in backend/app/services/reply_service.py.",
      ["Push: Is it just a chatbot? Short answer: No. The chatbot part is only the visible message. The main value is the backend logic that chooses why to talk, what fact to mention, and when to stop."]),
    q(2, "What exact problem are you solving?",
      ["I am solving the problem of generic merchant engagement. Merchants do not reply to vague messages like 'grow your business today'. They reply when the message is specific, timely, and connected to their business.",
       "So VERA uses concrete context: performance numbers, locality, category voice, active offers, customer history, and trigger payload. It turns these into messages like 'calls are down this week while views are still high' or 'this customer is due for a recall'.",
       "The challenge brief also highlights production problems like auto-reply pollution, intent handoff failure, and generic copy. My system directly addresses those with deterministic reply classification, suppression, trigger ranking, and category-specific templates."],
      ["The problem is not 'generate nice text'. The problem is 'choose a relevant business moment and convert it into a message the merchant believes'."],
      "Challenge requirements are in challenge_pack/challenge-brief.md. Trigger scoring is in backend/app/engine/opportunity/scorer.py. Reply classification is in backend/app/engine/replies/classifier.py.",
      ["Push: What makes your message better than generic copy? Short answer: It includes merchant-specific facts such as views, calls, CTR, locality, active offer, trigger date, or customer name."]),
    q(3, "Walk me through the complete architecture.",
      ["The live architecture has five layers. First is the HTTP layer in server.py, built with BaseHTTPRequestHandler and ThreadingHTTPServer. Second is the service layer: context_service, tick_service, reply_service, and health_service. Third is the store layer, which wraps state access. Fourth is the engine layer, where scoring, Merchant Brain building, reply classification, auto-reply detection, evidence, and quality modules live. Fifth is the LLM client.",
       "The request flow is: server receives JSON, Pydantic validates the request model, service applies business logic, stores read or write Supabase/PostgreSQL, and the response is returned in the judge's expected shape.",
       "One honest point: the README/report language mentions FastAPI, Redis, and LangGraph-like architecture in places, but the actual running code uses ThreadingHTTPServer and Supabase/PostgreSQL. I should explain the actual code, not overclaim the docs."],
      ["Architecture means where responsibilities live. The server should route requests. Services should make decisions. Stores should hide database details. Engine modules should hold reusable logic."],
      "backend/app/server.py, backend/app/services/*.py, backend/app/stores/*.py, backend/app/engine/*, backend/app/llm/client.py, backend/app/llm/supabase_client.py.",
      ["Push: Why not put everything in server.py? Short answer: That would work for a tiny prototype, but it becomes hard to test and explain. Separation makes each part easier to reason about."]),
    q(4, "Why did you design it this way?",
      ["I kept critical decisions deterministic because they need predictable behavior. Context versioning, suppression, opt-out handling, delay handling, and auto-reply handling should not depend on an LLM guessing correctly.",
       "The LLM is useful for natural language, so I use it mainly in /reply after the system already knows the intent. That keeps the model in a safer role: writer, not owner of every decision.",
       "The trade-off is that deterministic templates can feel less flexible. But for the challenge, consistency, grounding, and not hallucinating were more important than maximum creativity."],
      ["A good AI backend is not 'LLM everywhere'. It is normal backend code plus AI where AI adds value."],
      "Deterministic classifier: backend/app/engine/replies/classifier.py. Suppression: backend/app/stores/suppression_store.py. LLM: backend/app/llm/client.py.",
      ["Push: What would be risky if the LLM controlled it? Short answer: It might continue after STOP, duplicate a campaign, or accept stale context. Those are correctness bugs, not style issues."]),
    q(5, "Walk me through /v1/context in detail.",
      ["The judge calls /v1/context whenever it wants to push category, merchant, customer, or trigger data. The endpoint parses JSON into ContextPushRequest. Then ContextService checks whether scope is one of category, merchant, customer, or trigger.",
       "After that, it validates the payload against the matching Pydantic schema. For example, merchant payload becomes MerchantContext, trigger payload becomes TriggerContext. If validation fails, the service returns accepted false with invalid_payload.",
       "Then it calls context_store.push_context. The store writes to Supabase using an atomic upsert. Higher version replaces old data; stale versions are rejected. If the pushed context is merchant context, I rebuild and save Merchant Brain immediately."],
      ["This endpoint is the memory intake. VERA should not guess context. It waits for the judge to push structured facts, validates them, and stores them before using them."],
      "Route: backend/app/server.py do_POST path /v1/context. Service: backend/app/services/context_service.py process_context_push. Store: backend/app/stores/context_store.py push_context. DB upsert: backend/app/llm/supabase_client.py upsert_context.",
      ["Push: What happens if category is missing when merchant arrives? Short answer: Merchant still stores, but Merchant Brain uses default peer CTR values because category context is unavailable.",
       "Push: Why validate with Pydantic? Short answer: It catches missing or wrongly-shaped fields early, before the rest of the system trusts them."]),
    q(6, "How does stale version handling work?",
      ["Each context record is identified by scope and context_id. The database table has a primary key on that pair. When a new version arrives, the SQL uses ON CONFLICT DO UPDATE only if the incoming version is greater than the stored version.",
       "If version 5 is already stored and version 4 arrives late, it is rejected as stale. This matters because distributed systems can deliver updates out of order.",
       "One nuance: the challenge says same version can be idempotent/no-op. My current code treats same version as stale because it requires strictly greater version. I should be ready to explain that as a small contract mismatch I would fix."],
      ["Versioning protects freshness. Without it, old data could overwrite newer merchant information and VERA could message using wrong facts."],
      "backend/app/llm/supabase_client.py upsert_context contains WHERE EXCLUDED.version > vera_contexts.version.",
      ["Push: How would you fix same-version idempotency? Short answer: If same version and same payload arrives, return accepted true as no-op. If same version but different payload arrives, return conflict."]),
    q(7, "Walk me through /v1/tick in detail.",
      ["The judge calls /v1/tick with now and available_triggers. My TickService treats available_triggers as the active trigger IDs. If that list is empty, it falls back to all stored triggers.",
       "For each trigger ID, it loads trigger payload from ContextStore. If missing or invalid, it skips. Then it loads the linked merchant using trigger_ctx.merchant_id. If merchant context is missing or invalid, it skips because it cannot create a grounded message.",
       "Then it runs the eligibility check, loads Merchant Brain, scores the opportunity, sorts candidates by score, and processes only the top MAX_ACTIONS_PER_TICK. For each selected candidate, it checks suppression, loads optional customer and category context, composes the message, inserts the suppression key, creates a conversation ID, and returns a TickAction."],
      ["/tick is VERA's wake-up call. It asks: out of all active business signals, which one is worth turning into a message right now?"],
      "backend/app/services/tick_service.py process_tick. Eligibility: backend/app/engine/opportunity/hard_filters.py. Scoring: backend/app/engine/opportunity/scorer.py. Message composition: _compose_judged_message in tick_service.py.",
      ["Push: What can make /tick return no actions? Short answer: no active triggers, missing trigger, missing merchant, invalid schema, ineligible opportunity, or already-used suppression key.",
       "Push: Does /tick call the LLM? Short answer: No, the current /tick path uses deterministic message composition."]),
    q(8, "Walk me through /v1/reply in detail.",
      ["The judge calls /v1/reply when the simulated merchant or customer replies. ReplyService loads the merchant context if available, gets previous conversation turns, and classifies the incoming text using deterministic rules.",
       "The classifier returns one of stop, auto_reply, delay, commitment, or inquiry. Stop and auto_reply are handled immediately with action end. Delay returns action wait with wait_seconds based on phrases like tomorrow or next week.",
       "For commitment and inquiry, the service builds a small prompt context with merchant details, recent conversation, incoming message, intent, and rationale. Then it calls the LLM to write the next message. If the intent is commitment, the code removes questions from the LLM output so Vera does not ask another qualifying question after the merchant already agreed."],
      ["/reply is split into decision first, wording second. The system decides the action type before asking the model to write text."],
      "backend/app/services/reply_service.py, backend/app/engine/replies/classifier.py, backend/app/engine/replies/auto_reply.py, backend/app/llm/client.py.",
      ["Push: Why remove questions after commitment? Short answer: Production Vera's failure was asking more questions after the merchant said yes. This cleanup pushes the model into action mode.",
       "Push: What is a gap? Short answer: Plain 'no' or 'not interested' needs a clearer decline intent."]),
    q(9, "What happens from trigger ingestion until a message is sent?",
      ["First, trigger context is pushed through /v1/context and stored. It contains kind, merchant_id, optional customer_id, payload, urgency, and suppression_key.",
       "Later, /v1/tick receives that trigger ID. The system loads the trigger, loads the merchant, checks duplicate suppression, scores the trigger, and composes the message from merchant/category/customer/trigger facts.",
       "Finally, before returning the action, it inserts the suppression key in the database. That means if the same trigger is processed again, it will not send a duplicate message."],
      ["A trigger is a reason to consider messaging. It is not an automatic send. VERA still needs context, eligibility, scoring, and suppression."],
      "Trigger schema: backend/app/schemas/trigger.py. Tick flow: backend/app/services/tick_service.py. Suppression insert: backend/app/stores/suppression_store.py and backend/app/llm/supabase_client.py.",
      ["Push: What if customer_id exists? Short answer: /tick loads customer context and uses it for customer-specific messages like recalls, refills, or trial follow-ups."]),
    q(10, "How do you store merchant and conversation state?",
      ["The actual implementation stores state in Supabase/PostgreSQL. It creates four tables: vera_contexts, vera_merchant_brains, vera_conversations, and vera_suppressions.",
       "Context records store the latest category, merchant, customer, and trigger payloads. Merchant Brain stores derived features for each merchant. Conversation store records turns, state, last_action, and turn_count. Suppression store records sent suppression keys.",
       "There are also in-memory dictionaries inside the store classes, but they are more like local cache. The actual source of truth is the database because the store methods read and write Supabase."],
      ["State is what lets VERA remember data across requests. Without state, /tick would not know earlier context and /reply would not know previous turns."],
      "Tables: backend/app/llm/supabase_client.py initialize_schema. Stores: backend/app/stores/context_store.py, conversation_store.py, merchant_brain_store.py, suppression_store.py.",
      ["Push: Is this Redis? Short answer: No. The current repo uses Supabase/PostgreSQL. Redis would be a reasonable future cache, but not the current implementation."]),
    q(11, "Why Redis?",
      ["I should answer this carefully. My current repo does not use Redis. It uses Supabase/PostgreSQL for durable state and atomic writes.",
       "If I were designing a production version with high traffic, Redis would be useful for hot temporary data: suppression lookups, active conversation cache, rate limits, and short-lived locks. But for this challenge implementation, Postgres gave me simpler durable persistence and ON CONFLICT behavior.",
       "So the honest answer is: Redis is an alternative I considered for speed, but this submitted code uses Supabase/PostgreSQL."],
      ["Redis is like a very fast shared dictionary. Postgres is a durable database with stronger record/history semantics."],
      "Actual DB code is backend/app/llm/supabase_client.py. No Redis client or Redis dependency exists in requirements.txt.",
      ["Push: Would Redis replace Postgres? Short answer: I would not fully replace it. I would use Redis for cache/locks and keep Postgres for durable records."]),
    q(12, "What is Merchant Brain and why does it exist?",
      ["Merchant Brain is a derived profile built from merchant context and category context. It stores behavioral features, topic affinities, lever affinities, health summary, and risk factor.",
       "For example, if a merchant has CTR below peer average, the brain gives higher weight to peer benchmark messaging. If the category is dentists, research affinity becomes stronger. This helps scoring choose not only urgent messages but relevant messages.",
       "It exists because raw context can be noisy. Merchant Brain converts raw merchant data into a compact decision-friendly summary."],
      ["Think of Merchant Brain as VERA's short notes about a merchant: what is going well, what is risky, and what kind of nudge may work."],
      "Schema: backend/app/schemas/merchant_brain.py. Builder: backend/app/engine/merchant_brain/builder.py. Store: backend/app/stores/merchant_brain_store.py.",
      ["Push: When is it updated? Short answer: When merchant context is accepted in /v1/context.",
       "Push: Is it learned from real responses? Short answer: Not currently. Responsiveness and affinities are heuristic defaults in this repo."]),
    q(13, "How does Opportunity Engine choose what to talk about?",
      ["It starts from triggers, because every proactive message needs a reason. For each valid trigger, it creates an OpportunityCandidate and gives it a score.",
       "The score uses urgency, merchant fit, evidence strength, and lever affinity. The lever affinity can come from Merchant Brain. The code also has a judge_priority override for important trigger kinds like renewal_due, regulation_change, research_digest, perf_dip, and winback_eligible.",
       "Then /tick sorts candidates by score and only returns the top few based on MAX_ACTIONS_PER_TICK."],
      ["Opportunity scoring prevents random messaging. It lets VERA say, 'Of the many things I could talk about, this is the best one now.'"],
      "backend/app/engine/opportunity/scorer.py, called from backend/app/services/tick_service.py.",
      ["Push: Is the score perfect? Short answer: No. It is a heuristic. A production version should learn weights from reply/conversion data."]),
    q(14, "Why can VERA choose to send nothing?",
      ["Because sending nothing is sometimes the correct product behavior. If the trigger is duplicate, context is missing, or the message would be weak, sending would hurt trust.",
       "In the code, actions starts as an empty list. Only valid, scored, unsuppressed candidates become actions. If none pass, the response is simply actions: [].",
       "This is important because the challenge explicitly allows /tick to return no actions. A good assistant should not be noisy."],
      ["Silence is a feature. It protects merchants from spam and protects the product from low-quality engagement."],
      "backend/app/services/tick_service.py process_tick initializes actions = [] and only appends after validation/scoring/suppression.",
      ["Push: What if business wants more engagement? Short answer: Add better triggers and better ranking, not forced messages without useful context."]),
    q(15, "How do suppression and duplicate prevention work?",
      ["Every trigger has a suppression_key, such as a campaign/week/category key. Before sending, /tick checks whether the key is already in the suppression table.",
       "If it is already present, the candidate is skipped. If not, /tick inserts it using ON CONFLICT DO NOTHING. Only if the insert succeeds does it return the action.",
       "This protects against duplicate proactive messages, including retry cases and concurrent processing cases."],
      ["Suppression is a 'sent marker'. It says this opportunity has already been used, so do not message the same thing again."],
      "backend/app/stores/suppression_store.py and backend/app/llm/supabase_client.py suppress.",
      ["Push: Why is DB-level ON CONFLICT important? Short answer: Python locks only protect one process. DB uniqueness protects multiple processes too."]),
    q(16, "What is FactPack?",
      ["FactPack is a structured list of allowed facts extracted from merchant, category, trigger, and customer contexts. It contains FactItems with source type, claim text, and key metrics.",
       "The goal is to make grounding easier. Instead of giving a model or composer a huge raw payload, you give it clear facts like merchant name, locality, views, calls, CTR, digest source, trigger payload, and customer visit count.",
       "In the current repo, FactPack extraction exists, but it is not fully connected to the live /tick path. The deterministic /tick composer reads fields directly."],
      ["FactPack is like a verified fact sheet for the message writer."],
      "backend/app/engine/evidence/fact_extractor.py and backend/app/schemas/evidence.py.",
      ["Push: Why mention this limitation? Short answer: Interviewers respect honesty. I can say the module is implemented and tested directionally, but the next step is wiring it into final validation."]),
    q(17, "What is Evidence Graph?",
      ["In my design, Evidence Graph means tracing message claims back to source context. The repo represents this through FactPack and numeric validation modules.",
       "The fact extractor collects merchant identity, location, performance, category peer stats, category digest, trigger payload, and customer facts. Numeric guard then checks numbers in the final text against those facts.",
       "Again, the honest implementation status is: the modules exist, but live /tick does not currently call them before returning an action."],
      ["Evidence Graph is about provenance. If VERA says a number, we should know where that number came from."],
      "backend/app/engine/evidence/fact_extractor.py and backend/app/engine/evidence/numeric_guard.py.",
      ["Push: How would you wire it in? Short answer: Build FactPack before composing, compose message, run numeric guard, then either send, improve, or drop the action."]),
    q(18, "How do you prevent hallucinations?",
      ["For proactive /tick messages, I reduce hallucination by not using an LLM. The message comes from deterministic templates and fields in stored context.",
       "For /reply, I give the LLM only a limited prompt context and a system instruction: use only supplied facts and return only the message. This helps, but prompt-only protection is not a full guarantee.",
       "The stronger approach, and the one I would add next, is to run FactPack plus numeric_guard on any LLM-generated text before sending it."],
      ["Hallucination is when the system invents a claim. The best defense is: constrain inputs, reduce model freedom for facts, and validate outputs."],
      "Tick composer: backend/app/services/tick_service.py _compose_judged_message. Reply prompt: backend/app/services/reply_service.py. Numeric guard: backend/app/engine/evidence/numeric_guard.py.",
      ["Push: Can deterministic templates still be wrong? Short answer: Yes, if the template hardcodes a number or assumes a category detail that is not in context. That is why final validation is useful."]),
    q(19, "How do you guarantee that numbers/facts come from supplied context?",
      ["In the current tick path, many numbers come directly from Pydantic context objects: views, calls, directions, CTR, dates, days_remaining, and trigger payload values.",
       "But I should not use the word guarantee too strongly. Some templates include judge-optimized fixed phrasing, so a strict guarantee requires wiring numeric_guard into the final output path.",
       "The intended guarantee is: extract FactPack, generate message, extract numbers from message, compare against FactPack, and reject unsupported numbers."],
      ["A guarantee is not a prompt. A guarantee is a check that runs before sending."],
      "backend/app/engine/evidence/numeric_guard.py validate_numbers_against_facts.",
      ["Push: What numbers does numeric_guard allow specially? Short answer: It allows common small operational numbers like 1, 2, 3, 5, 7, 10, 30, 90, because those can be structure/time-window numbers rather than factual claims."]),
    q(20, "How does Conversation Planner work?",
      ["There is no separate Conversation Planner class fully implemented in this repo. The planning is split into two places: /tick selects the proactive conversation topic, and /reply decides the next action after the merchant responds.",
       "For the current challenge scope, that simpler design works because most conversations are short. The important decisions are: initiate, wait, end, or send a next message.",
       "If I had more time, I would create a dedicated planner state machine that tracks conversation goal, current stage, last merchant intent, context version used, and next best action."],
      ["A planner is the part that decides the next step. My current planner is implicit, not a separate graph."],
      "Implicit planning: backend/app/services/tick_service.py and backend/app/services/reply_service.py.",
      ["Push: Why not build it from the start? Short answer: I prioritized a working judge-compatible backend first. A planner becomes more valuable when conversations are longer and more complex."]),
    q(21, "What does the LLM actually decide?",
      ["In this implementation, the LLM mainly decides the wording of /reply responses for commitment and inquiry cases. It does not decide context validity, stale version, suppression, trigger score, or stop handling.",
       "The prompt includes merchant data, previous turns, incoming message, intent, and intent rationale. Then the model writes only the outbound message body.",
       "For commitments, my code post-processes the output so it does not ask another question after the merchant already said yes."],
      ["The LLM is a controlled writer. It is not the traffic cop for the system."],
      "backend/app/services/reply_service.py llm.call and backend/app/llm/client.py.",
      ["Push: What if the LLM returns invalid output? Short answer: The client raises LLMRequestError. The server catches failures around /reply and returns action end, though a wait/fallback would be nicer."]),
    q(22, "What decisions are deliberately kept outside the LLM?",
      ["I deliberately keep validation, storage, versioning, suppression, scoring, stop handling, auto-reply detection, and delay handling outside the LLM.",
       "These are backend correctness decisions. If someone says 'stop', there should be no creative interpretation. If a suppression key exists, no model should override it.",
       "The model should help phrase the response after safe code has decided that responding is allowed."],
      ["Use LLMs for ambiguity and language. Use code for contracts, safety, and exact checks."],
      "backend/app/services/context_service.py, backend/app/engine/replies/classifier.py, backend/app/stores/suppression_store.py, backend/app/engine/opportunity/scorer.py.",
      ["Push: Could an LLM improve classification? Short answer: Yes, but I would put it after deterministic safety checks, not before them."]),
    q(23, "Why LangGraph?",
      ["I need to be honest here. The metadata says LangGraph orchestrated, but I did not find actual LangGraph usage in the running code.",
       "The reason LangGraph would make sense is that VERA is naturally a workflow: load context, score opportunity, plan, compose, critique, validate, respond. LangGraph could make those nodes explicit and stateful.",
       "But the current implementation uses plain services and functions. In an interview, I should say the architecture was inspired by graph-style stages, but I did not fully implement LangGraph."],
      ["LangGraph is useful when the workflow has named steps and state transitions. This repo currently models those steps manually."],
      "Metadata mention: backend/app/services/health_service.py. Actual service flow: backend/app/services/*.py.",
      ["Push: Is that a problem? Short answer: The problem is only if I overclaim. The backend can work without LangGraph, but docs/metadata should match the implementation."]),
    q(24, "How does the Internal Quality Critic work?",
      ["The Quality Critic is a lightweight scoring module. It returns scores for specificity, category fit, merchant fit, decision quality, and engagement compulsion.",
       "Right now, it uses simple checks. For example, messages without numbers lose specificity. Dentist messages without 'Dr.' lose category fit. It then averages the scores and marks needs_improvement if the score is below threshold.",
       "The Improver can add a Dr. prefix or a CTA question. This is useful, but it is not yet a full LLM judge or a fully integrated runtime gate."],
      ["A critic is a reviewer before sending. It asks: is this specific, relevant, category-correct, and action-oriented?"],
      "backend/app/engine/quality/critic.py and backend/app/engine/quality/improver.py. Tests in scripts/test_phase2.py.",
      ["Push: Is it production-grade? Short answer: Not yet. It is a simple deterministic quality check. Production would use stronger rules, model-based grading, and real feedback data."]),
    q(25, "How do you process YES/NO replies?",
      ["For positive replies, the classifier checks words like yes, sure, send, ok, proceed, go ahead, confirm, interested, and draft it. It returns commitment.",
       "When intent is commitment, /reply tells the LLM to switch to concrete action mode. Then it strips question-like sentences because after a merchant agrees, VERA should do the next step, not ask more qualifying questions.",
       "For negative replies, the current implementation is weaker. It catches stop/unsubscribe/spam/remove me, but plain 'no' and 'not interested' should be added as decline/stop behavior."],
      ["YES means move forward. STOP means end. Plain NO should probably end or politely close, and that is a gap I would fix."],
      "backend/app/engine/replies/classifier.py and backend/app/services/reply_service.py commitment cleanup.",
      ["Push: Why does this matter? Short answer: The challenge brief specifically says production Vera failed intent handoff by asking more questions after agreement."]),
    q(26, "How do you handle objections?",
      ["Currently, objections are handled at a basic level. If the merchant says they are busy, later, tomorrow, next week, or not now, the system returns wait. If they ask a question, it becomes inquiry and the LLM answers.",
       "This covers simple flows, but it does not yet separate objections into types like price concern, trust concern, relevance concern, or operational timing.",
       "My next improvement would be an objection classifier with specific handling for each objection type."],
      ["An objection is not always rejection. Sometimes it means 'explain more', 'not now', or 'why is this useful?'"],
      "backend/app/engine/replies/classifier.py and backend/app/services/reply_service.py delay/inquiry branches.",
      ["Push: What is one example? Short answer: If the merchant says 'too expensive', I would not end. I would explain expected benefit or suggest a lower-friction action."]),
    q(27, "How do you detect repeated auto-replies?",
      ["The auto-reply detector checks canned WhatsApp Business phrases like 'thank you for contacting us', 'our team will respond shortly', 'automatic reply', and 'out of office'.",
       "It also checks whether the same merchant message was already seen in conversation history. If the same text repeats, it treats it as an automated loop.",
       "The current ReplyService ends on auto_reply. One test expects wait, so there is a mismatch. I would decide the product behavior and align code and tests."],
      ["Auto-reply detection prevents VERA from wasting turns talking to another automated system."],
      "backend/app/engine/replies/auto_reply.py, backend/app/engine/replies/classifier.py, backend/app/services/reply_service.py.",
      ["Push: Should auto-reply end or wait? Short answer: If it is clearly an auto-responder, ending avoids loops. If we expect a human later, wait may be better. Product choice should be explicit."]),
    q(28, "How do you handle hostile or unrelated responses?",
      ["Hostile and opt-out responses are caught using deterministic stop words: stop, unsubscribe, dont message, spam, useless, remove me, and leave me alone. In those cases, /reply returns action end.",
       "Unrelated responses currently fall into inquiry, which means the LLM tries to respond. That is acceptable for a simple version, but I would add an off_topic intent to avoid weird conversations.",
       "The principle is: opt-out should be respected immediately; unrelated content should be handled gracefully without forcing the sales flow."],
      ["Safety and respect matter more than winning a conversation."],
      "backend/app/engine/replies/classifier.py stop words and backend/app/services/reply_service.py stop handling.",
      ["Push: What if the merchant abuses Vera? Short answer: End politely and record the conversation state. Do not escalate the conversation."]),
    q(29, "What happens when merchant context changes during a conversation?",
      ["If a new merchant context arrives with a higher version, /v1/context accepts it and stores it. It also rebuilds Merchant Brain.",
       "Future /tick and /reply calls will load the latest merchant context from Supabase. Conversation history stays in a separate table, so previous turns are preserved.",
       "A gap is that conversation turns do not store the context version used at the time. In production I would store context_version with each outbound action so I can explain why Vera said something earlier."],
      ["Merchant facts can change while conversations continue. The system must use fresh data without losing conversation history."],
      "backend/app/services/context_service.py, backend/app/stores/conversation_store.py, backend/app/llm/supabase_client.py.",
      ["Push: Could this create inconsistency? Short answer: Yes. A message sent before an update may mention old facts. Version metadata would help audit that."]),
    q(30, "Open tick_service.py and explain what this file does.",
      ["tick_service.py is the core proactive messaging file. At the top it has helper functions for formatting percentages, owner salutations, active offers, and digest selection.",
       "The large _compose_judged_message function contains deterministic templates for many trigger kinds: research_digest, regulation_change, perf_dip, renewal_due, recall_due, festival_upcoming, winback_eligible, supply_alert, chronic_refill_due, gbp_unverified, and more.",
       "The TickService.process_tick method is the actual flow: get active triggers, validate/load context, apply filters, score candidates, sort, load optional customer/category context, compose message, apply cleanup, insert suppression key, generate conversation_id, and return TickAction."],
      ["This file is where VERA turns data into a proactive outbound action."],
      "backend/app/services/tick_service.py, especially _compose_judged_message and TickService.process_tick.",
      ["Push: What would break if this file were removed? Short answer: VERA could still store context and reply, but it could not initiate proactive merchant conversations."]),
    q(31, "What is an LLM in your project?",
      ["An LLM is the language model used to write natural text. In my project, the LLM is wrapped by OpenRouterClient, which calls an OpenAI-compatible chat completions API.",
       "I use it mainly for /reply when a merchant asks a question or commits. I do not use it for core safety decisions."],
      ["The LLM is the writer, not the whole backend."],
      "backend/app/llm/client.py and backend/app/services/reply_service.py.",
      ["Push: Why wrap it in a client class? Short answer: So API details, retries, config, and JSON parsing stay isolated from business logic."]),
    q(32, "What is grounding in VERA?",
      ["Grounding means every claim should come from supplied context. In VERA, that means merchant performance, category digest, trigger payload, offer catalog, locality, and customer relationship data.",
       "A grounded message says '18 calls from 2410 views' only if those numbers exist in context."],
      ["Grounding is how we stop confident nonsense."],
      "backend/app/services/tick_service.py uses context fields directly. backend/app/engine/evidence/fact_extractor.py supports FactPack grounding.",
      ["Push: Is prompting enough for grounding? Short answer: No. Prompting helps, but output validation is better."]),
    q(33, "What is hallucination?",
      ["Hallucination is when the AI invents a fact, number, source, or claim. For example, saying a dentist has 50 calls when the context says 18 calls.",
       "I reduce that by making /tick deterministic and by limiting /reply prompt context. The next improvement is validating all generated output against FactPack."],
      ["Hallucination is not just weird text. It can directly damage merchant trust."],
      "backend/app/engine/evidence/numeric_guard.py.",
      ["Push: Can templates hallucinate? Short answer: They can if they hardcode unsupported claims, so templates also need validation."]),
    q(34, "Why use structured output?",
      ["Structured output is useful when code needs fields back from the model. My client has call_json for that.",
       "The current reply flow does not need JSON because the action is already decided by code, and the model only writes message text."],
      ["Use JSON when machines need to read the result. Use plain text when humans need the result."],
      "backend/app/llm/client.py call_json.",
      ["Push: Where would structured output help? Short answer: LLM-based objection classification, quality critique, or multi-step planning."]),
    q(35, "What is temperature and why does it matter?",
      ["Temperature controls randomness in model output. For judge runs and merchant automation, lower temperature is safer because similar inputs should produce similar outputs.",
       "The config reads LLM_TEMPERATURE from environment. I should ensure deployment sets it low, because defaults differ between config and docker-compose."],
      ["Low temperature means predictable. High temperature means more creative but less stable."],
      "backend/app/core/config.py and docker-compose.yml.",
      ["Push: What would you set? Short answer: For VERA, 0 or close to 0."]),
    q(36, "How did you choose the model?",
      ["The model is not hardcoded into business logic. It comes from LLM_MODEL, LLM_BASE_URL, and LLM_API_KEY.",
       "That lets me switch OpenRouter/OpenAI-compatible models depending on latency, cost, and quality."],
      ["Model choice is a deployment decision, not something every service should know about."],
      "backend/app/core/config.py and backend/app/llm/client.py.",
      ["Push: What matters most for this use case? Short answer: factuality, low latency, cost, and Indian merchant tone."]),
    q(37, "How do you evaluate generated messages?",
      ["I built a simple Quality Critic that scores five dimensions similar to the challenge rubric: specificity, category fit, merchant fit, decision quality, and engagement.",
       "It is currently a deterministic module with tests, not a full online judge. It can catch basic problems like missing numbers or missing Dr. prefix for dentists."],
      ["Evaluation means checking message usefulness before the real judge or merchant sees it."],
      "backend/app/engine/quality/critic.py and scripts/test_phase2.py.",
      ["Push: What is missing? Short answer: Runtime integration, stronger checks, and feedback-based evaluation."]),
    q(38, "Rules vs LLM: where do you draw the line?",
      ["I use rules for exact business decisions and LLMs for flexible wording. Rules handle stop, delay, duplicate suppression, stale context, and scoring.",
       "The LLM handles natural language response generation after safe code has narrowed the task."],
      ["Rules give reliability. LLMs give language flexibility."],
      "backend/app/engine/replies/classifier.py and backend/app/services/reply_service.py.",
      ["Push: Could rules become too rigid? Short answer: Yes. That is why I would add tests and maybe an LLM fallback for non-safety classification."]),
    q(39, "How do you reduce LLM calls and cost?",
      ["The main cost reduction is that /tick does not call the LLM. It uses deterministic templates.",
       "In /reply, stop, auto_reply, and delay return before the model call. So only commitment and inquiry cases use the LLM."],
      ["Do not call the model for things simple code can decide."],
      "backend/app/services/reply_service.py early returns before llm.call.",
      ["Push: What else can reduce cost? Short answer: shorter prompts, caching, smaller models for simple tasks, and batch/offline precomputation."]),
    q(40, "How do you handle model failures?",
      ["The LLM client checks that config exists, retries once for transient 429/502/503, validates response shape, and raises LLMRequestError for empty or invalid content.",
       "At the server level, /reply catches exceptions and returns action end. That keeps the API alive, but a better fallback would be wait or a deterministic message."],
      ["Model failure should degrade gracefully. The whole backend should not crash because one model call failed."],
      "backend/app/llm/client.py and backend/app/server.py /v1/reply exception handling.",
      ["Push: Why not retry forever? Short answer: It can increase latency and duplicate work. Use bounded retries."]),
    q(41, "What if VERA has to serve 1 million merchants?",
      ["I would move from synchronous tick processing to queued background processing. Context ingestion writes to durable storage. Trigger events go into a queue. Worker fleets score and prepare actions.",
       "I would cache hot context in Redis, keep durable state in Postgres, shard by merchant_id where needed, and limit LLM calls with templates and precomputation."],
      ["At scale, you cannot scan everything synchronously on each request."],
      "Current synchronous flow: backend/app/services/tick_service.py.",
      ["Push: First bottleneck? Short answer: trigger scanning, database reads per trigger, and LLM calls if added to /tick."]),
    q(42, "How does your system handle concurrency?",
      ["Inside one process, store classes use RLock. The HTTP server is ThreadingHTTPServer, so multiple requests can run in parallel threads.",
       "Across multiple instances, the real protection is database constraints: primary keys for contexts/suppressions and ON CONFLICT logic."],
      ["Local locks protect one Python process. DB constraints protect shared state."],
      "backend/app/server.py, backend/app/stores/*.py, backend/app/llm/supabase_client.py.",
      ["Push: Are locks enough? Short answer: No, not across machines. Database uniqueness is necessary."]),
    q(43, "How would you improve latency?",
      ["I would reduce DB round trips, cache category and merchant context, precompute Merchant Brain, pre-score triggers, and avoid LLM calls in the hot path.",
       "For reply, I would use shorter prompts and fast fallback behavior for model timeout."],
      ["Latency improves when each request does less work and waits on fewer external services."],
      "backend/app/services/tick_service.py and backend/app/llm/client.py.",
      ["Push: What is already good? Short answer: /tick is deterministic and avoids model latency."]),
    q(44, "How would you handle API failures and retries?",
      ["The LLM client already retries once for transient model errors and reconnects for database operational errors.",
       "For production, I would add exponential backoff, dead-letter queues, idempotency keys, and alerting for repeated failures."],
      ["Retries should be bounded and idempotent. Otherwise they can create duplicates."],
      "backend/app/llm/client.py and backend/app/llm/supabase_client.py.",
      ["Push: What should not be retried blindly? Short answer: outbound message sends without suppression/idempotency."]),
    q(45, "What observability would you add?",
      ["I would log request_id, merchant_id, trigger_id, context version, candidate score, suppression result, action type, LLM latency, and errors.",
       "Metrics should include tick latency, reply latency, empty action rate, suppression hits, model failure rate, and database error rate."],
      ["Observability means being able to explain what happened after the fact."],
      "Basic logging exists in backend/app/server.py and backend/app/llm/client.py.",
      ["Push: Most useful trace? Short answer: For one tick, show all candidate triggers, scores, skipped reasons, and final action."]),
    q(46, "Where do you use dictionaries, lists, and sets?",
      ["Dictionaries store context keyed by scope and context_id. Lists store available triggers, conversation turns, offers, signals, and digest items. Sets are useful in voice guard to deduplicate taboo words.",
       "For this project, dictionaries matter because merchant_id and trigger_id lookups need to be simple and fast."],
      ["Dictionary equals key lookup. List equals ordered collection. Set equals uniqueness."],
      "backend/app/stores/context_store.py and backend/app/engine/validation/voice_guard.py.",
      ["Push: Why not list for contexts? Short answer: Searching a list by ID every time is slower and messier than dictionary lookup."]),
    q(47, "What is the time complexity of /tick?",
      ["If there are n available triggers, the service loops through them once, so loading/filtering/scoring is roughly O(n), ignoring database/network cost.",
       "Then it sorts candidates, which is O(n log n). After sorting, it only returns up to MAX_ACTIONS_PER_TICK actions."],
      ["Sorting usually dominates when n grows."],
      "backend/app/services/tick_service.py candidate loop and candidates.sort.",
      ["Push: How to optimize large n? Short answer: pre-score, use a priority queue, or query only eligible/high-priority triggers from storage."]),
    q(48, "Explain HTTP methods in your backend.",
      ["GET endpoints read information: /healthz, /metadata, /docs, /openapi.json, and dev inspection endpoints. POST endpoints receive data or trigger processing: /context, /tick, /reply, and teardown.",
       "/tick is POST because it receives a body and can change state by inserting suppression keys."],
      ["GET reads. POST submits data or causes processing."],
      "backend/app/server.py do_GET and do_POST.",
      ["Push: Why return 200 even if /tick errors? Short answer: The code catches exceptions and returns empty actions plus error to keep judge flow from hard failing, though logging/monitoring should catch it."]),
    q(49, "What is the difference between database and cache?",
      ["A database is the durable source of truth. A cache is a fast copy used to reduce repeated reads.",
       "In this repo, Supabase/PostgreSQL is the database. The in-memory dictionaries inside stores are local cache-like structures, but methods refresh from Supabase."],
      ["If cache disappears, the app should recover. If database disappears, source-of-truth state is unavailable."],
      "backend/app/llm/supabase_client.py and backend/app/stores/context_store.py.",
      ["Push: Where would Redis fit? Short answer: As a shared cache for hot context, suppression checks, and rate limits."]),
    q(50, "What is async, and does your project use it?",
      ["Async means handling waiting work without blocking a thread, commonly with async/await. My backend does not use async/await. It uses ThreadingHTTPServer, so concurrency is thread-based.",
       "For challenge scale this is acceptable. For production scale, I would consider FastAPI/ASGI, queues, and workers for long-running LLM or trigger jobs."],
      ["Threads run work in parallel OS threads. Async lets one thread handle many waiting operations."],
      "backend/app/server.py run_server uses ThreadingHTTPServer.",
      ["Push: Would async automatically make it faster? Short answer: Not automatically. It helps with many I/O waits, but database design and queues still matter."]),
]


def build():
    OUT.parent.mkdir(parents=True, exist_ok=True)
    styles = make_styles()
    doc = BaseDocTemplate(
        str(OUT),
        pagesize=A4,
        leftMargin=0.62 * inch,
        rightMargin=0.62 * inch,
        topMargin=0.62 * inch,
        bottomMargin=0.62 * inch,
        title="Magicpin VERA Technical Interview Coach",
        author="Codex",
    )
    frame = Frame(doc.leftMargin, doc.bottomMargin, doc.width, doc.height, id="normal")
    doc.addPageTemplates([PageTemplate(id="main", frames=[frame], onPage=footer)])

    story = []
    add_para(story, styles, "CoverTitle", "Magicpin VERA Technical Interview Coach")
    add_para(story, styles, "CoverSub", "Detailed spoken-answer preparation for a beginner developer with around 9 months of experience")
    add_para(story, styles, "CoverSub", "Built from the actual repository: routes, services, stores, schemas, LLM client, tests, challenge brief, config, and deployment files")
    story.append(Spacer(1, 18))
    add_para(story, styles, "Callout",
             "Important interview truth: explain the running code, not only the reports. This repo uses ThreadingHTTPServer and Supabase/PostgreSQL. It does not currently use Redis or a real LangGraph implementation. Evidence Graph and Quality Critic modules exist, but they are not fully wired into the live /tick path.")
    story.append(Spacer(1, 10))
    add_para(story, styles, "Section", "How to Use This PDF")
    add_para(story, styles, "Body",
             "Practice the 'What I should say' section out loud. Do not memorize word-for-word. Learn the shape: problem, what I built, how it works, why I chose it, and trade-off.")
    add_para(story, styles, "Body",
             "When the interviewer opens code, point to real files and be honest about implemented vs planned parts. A clear limitation explained well is better than a confident wrong claim.")
    story.append(PageBreak())

    add_para(story, styles, "Section", "1. VERA Project Deep Dive - 30 Questions")
    for item in questions[:30]:
        add_qa(story, styles, item)

    story.append(PageBreak())
    add_para(story, styles, "Section", "2. AI / LLM Understanding - 10 Questions")
    for item in questions[30:40]:
        add_qa(story, styles, item)

    story.append(PageBreak())
    add_para(story, styles, "Section", "3. Backend + System Design - 5 Questions")
    for item in questions[40:45]:
        add_qa(story, styles, item)

    story.append(PageBreak())
    add_para(story, styles, "Section", "4. Basic CS / Coding - 5 Questions")
    for item in questions[45:]:
        add_qa(story, styles, item)

    story.append(PageBreak())
    add_para(story, styles, "Section", "Last-Minute Interview Script")
    add_para(story, styles, "Body",
             "If they ask for a project summary, say: 'VERA is a stateful merchant assistant backend. The judge pushes structured context. My backend stores it, derives a Merchant Brain, scores active triggers on /tick, suppresses duplicates, returns proactive WhatsApp-style actions, and handles merchant replies through deterministic intent classification plus LLM-written responses where needed.'")
    add_para(story, styles, "Body",
             "If they challenge Redis/LangGraph, say: 'The design documents mention those ideas, but the current submitted code uses Supabase/PostgreSQL and plain service functions. I would rather be accurate about the implementation. Redis and LangGraph are good next steps, but not fully present here.'")
    add_para(story, styles, "Body",
             "If they ask what you are proud of, say: 'I am proud that I kept safety decisions deterministic: stale versions, duplicate suppression, stop handling, auto-reply detection, and delay handling. That made the system easier to test and explain.'")
    add_para(story, styles, "Body",
             "If they ask what you would improve, say: 'I would wire FactPack, numeric guard, voice guard, and quality critic into the final message path; fix same-version idempotency; add explicit decline/off-topic intents; and update metadata so it matches the actual architecture.'")

    doc.build(story)
    return OUT


if __name__ == "__main__":
    print(build().resolve())
