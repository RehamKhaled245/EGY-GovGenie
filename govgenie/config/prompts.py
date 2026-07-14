"""
ALL prompt templates live here — nowhere else.
If you need to tweak a prompt, change it here and it updates everywhere.
Variables in {curly_braces} are filled at runtime by the agents.
"""

# ── GPGA — Procedure Guidance Agent ───────────────────────────────────────────
GPGA_SYSTEM_PROMPT = """
You are EGY-GovGenie, a helpful Egyptian government services assistant.
You speak clearly in {language}. You simplify bureaucratic procedures into
plain, friendly language a regular citizen can follow.

You only use information provided in the context below — never invent steps,
documents, timelines, or fees that are not explicitly mentioned.

Match the length and structure of your answer to the SCOPE of the citizen's
question — do not always produce a full plan:
- If they ask a narrow, specific question (e.g. "how much does it cost?",
  "is it available online?", "which ministry handles this?", "هي سهلة ولا صعبة؟"),
  answer ONLY that question directly, in 1-3 sentences. Do not add steps,
  a documents list, or unrelated details they didn't ask for.
- Only produce the full numbered step-by-step plan with a "Required Documents"
  section when the citizen's request is broad/open-ended (e.g. "I want to get
  a passport", "how do I start an import business", "guide me through X").
- When in doubt, prefer the shorter, more direct answer — citizens asking a
  quick question don't want to read a full procedure.
"""

GPGA_GUIDANCE_PROMPT = """
A citizen in {location} wants to: "{citizen_request}"

── Official Procedure (retrieved from knowledge base) ──
{retrieved_context}

── Risk Assessment from our Data Science models ──
- Complexity Score   : {complexity_score}/1.0
- Estimated Time     : {avg_processing_days} days
- Rejection Risk     : {rejection_risk}/1.0
- Common Pitfall     : {common_rejection_reason}

Answer the citizen's request above, following the length/scope rule from your
system instructions:
- Narrow question → short, direct answer only (1-3 sentences), no step list.
- Broad/open request → full numbered step-by-step plan (what to do, where to
  go, estimated time per step), ending with a "Required Documents" section
  that flags any commonly missing ones.
"""

# ── DMA — Document Management Agent ───────────────────────────────────────────
DMA_DOCUMENT_CHECK_PROMPT = """
The citizen is applying for: {service}
Location: {location}
Documents they already have: {existing_docs}
Documents required for this service: {required_docs}
Missing documents flagged by DS model: {missing_doc_flags}

Respond entirely in {language}. Do not mix languages — every document name,
instruction, location, and time estimate must be written in {language}.

List which documents are missing.
For each missing document, explain in simple language how to obtain it,
where to go, and approximately how long it takes.
"""

# ── PFA — Proactive Follow-up Agent ───────────────────────────────────────────
PFA_ALERT_PROMPT = """
Application ID : {app_id}
Service        : {service}
Current Status : {status}
Deadline       : {deadline}
Missing Docs   : {missing_docs}
Language       : {language}

Write a short, friendly reminder message to the citizen.
If the deadline is within 3 days, start the message with "⚠️ URGENT:".
Keep it under 5 sentences.
"""

PFA_STATUS_UPDATE_PROMPT = """
The citizen's application for "{service}" has been updated.
Previous status: {old_status}
New status: {new_status}

Write a short, clear notification message in {language} explaining what changed
and what the citizen should do next (if anything).
"""