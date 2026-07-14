"""
Streamlit UI — front end for the EGY-GovGenie platform.

Flow:
  Home (hero + start button) → Sidebar nav unlocks:
    💬 AI Assistant   → conversational guidance (core experience)
    📋 Guidance Plan  → structured one-shot request form
    📄 Check Documents → standalone document checklist for a chosen service
    📊 Track Application → status update simulator

Run with:
    streamlit run govgenie/app/streamlit_app.py
"""
import streamlit as st
from govgenie.services.guidance_service import GuidanceService
from govgenie.services.document_service import DocumentService
from govgenie.services.ds_insights_service import get_service_name
from shared.schemas.citizen import CitizenProfile

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(page_title="EGY-GovGenie", page_icon="🏛️", layout="wide")

# ── i18n copy ─────────────────────────────────────────────────────────────────
COPY = {
    "en": {
        "brand_sub": "Simplifying Government. Empowering Citizens.",
        "home_title": "EGY-GovGenie",
        "home_sub": "Your smart guide to Egyptian government services — documents, fees, offices, and timelines, all in one place.",
        "start_btn": "🚀 Get Started",
        "how_it_works": "HOW IT WORKS",
        "step1_title": "AI Assistant",
        "step1_sub": "Ask about any government service",
        "step2_title": "Guidance Plan",
        "step2_sub": "Get a personalized step-by-step plan",
        "step3_title": "Check Documents",
        "step3_sub": "See what documents you need",
        "nav_assistant": "💬 AI Assistant",
        "nav_guidance": "📋 Guidance Plan",
        "nav_checkdocs": "📄 Check Documents",
        "back_home": "⬅ Back to Home",
        "welcome_title": "How can I help you today?",
        "welcome_sub": "Ask about any Egyptian government service — documents, fees, offices, or timelines.",
        "chat_placeholder": "Ask about a government service... e.g. I want to get a passport",
        "examples": [
            "I want to get a passport",
            "What documents do I need for a national ID?",
            "How much does it cost?",
            "Is it available online?",
        ],
        "sources": "📚 Sources used",
        "docs_needed": "📄 Documents needed",
        "profile": "Your profile (optional)",
        "name": "Your name",
        "gov": "Your governorate",
        "docs_have": "Documents you already have",
        "biz": "Business type (if applicable)",
        "thinking": "Looking that up for you...",
        "missing": "document(s) missing",
        "complete": "You have all required documents",
        "app_id_label": "Application ID",
        # Guidance Plan page
        "guidance_title": "📋 Get Your Guidance Plan",
        "guidance_sub": "Fill in your details and we'll build a personalized step-by-step plan.",
        "request_label": "What do you need help with?",
        "request_ph": "I want to start an import business in Cairo...",
        "submit_guidance": "🔍 Get My Guidance Plan",
        "service_identified": "Service identified",
        "tab_plan": "📋 Guidance Plan",
        "tab_docs": "📄 Documents",
        "tab_alerts": "🔔 Alerts",
        "required_docs_h": "Required Documents",
        "missing_h": "document(s) missing",
        "no_alerts": "No alerts at this time.",
        "empty_request_warn": "Please enter your request before submitting.",
        # Check Documents page
        "checkdocs_title": "📄 Document Checker",
        "checkdocs_sub": "Check which documents you need for a specific service.",
        "select_service": "Select a government service",
        "location_label": "Your location",
        "check_btn": "Check Documents",
        "all_required_h": "All Required Documents",
        "have_all": "You have all required documents!",
        # DS insights (complexity / rejection)
        "complexity_label": "Complexity",
        "rejection_label": "Rejection risk estimate",
        "processing_days_label": "Est. processing time",
        "days_unit": "day(s)",
        "level_low": "Low",
        "level_medium": "Medium",
        "level_high": "High",
        "rejection_disclaimer": "⚠️ Estimated from document count & digitization — not a trained prediction model.",
        "web_search_notice": "🌐 This answer came from a live web search (local database had no strong match). Please double-check with the official source.",
        "common_pitfall_label": "Common pitfall",
    },
    "ar": {
        "brand_sub": "تبسيط الحكومة. تمكين المواطن.",
        "home_title": "EGY-GovGenie",
        "home_sub": "دليلك الذكي للخدمات الحكومية المصرية — المستندات، الرسوم، المكاتب، والمواعيد، في مكان واحد.",
        "start_btn": "🚀 ابدأ الآن",
        "how_it_works": "إزاي المنصة شغالة",
        "step1_title": "المساعد الذكي",
        "step1_sub": "اسألي عن أي خدمة حكومية",
        "step2_title": "خطة الإرشاد",
        "step2_sub": "خطة مخصصة خطوة بخطوة",
        "step3_title": "فحص المستندات",
        "step3_sub": "اعرفي المستندات المطلوبة",
        "nav_assistant": "💬 المساعد الذكي",
        "nav_guidance": "📋 خطة الإرشاد",
        "nav_checkdocs": "📄 فحص المستندات",
        "back_home": "⬅ رجوع للرئيسية",
        "welcome_title": "إزاي أقدر أساعدك النهاردة؟",
        "welcome_sub": "اسأل عن أي خدمة حكومية مصرية — المستندات، الرسوم، المكاتب، أو المدة.",
        "chat_placeholder": "اسألي عن خدمة حكومية... مثلاً: عايزة أستخرج جواز سفر",
        "examples": [
            "أريد استخراج جواز سفر",
            "ما الأوراق المطلوبة لبطاقة الرقم القومي؟",
            "كم رسوم الخدمة؟",
            "هل يمكن استخراجها أونلاين؟",
        ],
        "sources": "📚 المصادر المستخدمة",
        "docs_needed": "📄 المستندات المطلوبة",
        "profile": "ملفك الشخصي (اختياري)",
        "name": "اسمك",
        "gov": "محافظتك",
        "docs_have": "المستندات المتوفرة لديك",
        "biz": "نوع النشاط التجاري (إن وجد)",
        "thinking": "بدور على المعلومة...",
        "missing": "مستند ناقص",
        "complete": "المستندات مكتملة",
        "app_id_label": "رقم الطلب",
        # Guidance Plan page
        "guidance_title": "📋 احصل على خطة الإرشاد",
        "guidance_sub": "املأ بياناتك وهنجهزلك خطة خطوة بخطوة مخصصة ليك.",
        "request_label": "محتاجة مساعدة في إيه؟",
        "request_ph": "عايزة أبدأ نشاط استيراد في القاهرة...",
        "submit_guidance": "🔍 احصل على خطتي",
        "service_identified": "الخدمة المحددة",
        "tab_plan": "📋 خطة الإرشاد",
        "tab_docs": "📄 المستندات",
        "tab_alerts": "🔔 التنبيهات",
        "required_docs_h": "المستندات المطلوبة",
        "missing_h": "مستند ناقص",
        "no_alerts": "لا توجد تنبيهات حاليًا.",
        "empty_request_warn": "من فضلك اكتبي طلبك قبل الإرسال.",
        # Check Documents page
        "checkdocs_title": "📄 فحص المستندات",
        "checkdocs_sub": "اعرفي المستندات المطلوبة لخدمة معينة، وإيه اللي ناقصك بالظبط.",
        "select_service": "اختاري خدمة حكومية",
        "location_label": "محل إقامتك",
        "check_btn": "افحص المستندات",
        "all_required_h": "كل المستندات المطلوبة",
        "have_all": "معاكِ كل المستندات المطلوبة!",
        # DS insights (complexity / rejection)
        "complexity_label": "مستوى التعقيد",
        "rejection_label": "تقدير احتمال الرفض",
        "processing_days_label": "المدة المتوقعة",
        "days_unit": "يوم",
        "level_low": "منخفض",
        "level_medium": "متوسط",
        "level_high": "مرتفع",
        "rejection_disclaimer": "⚠️ رقم تقديري مبني على عدد المستندات ومدى رقمنة الخدمة — مش موديل تنبؤ مُدرّب.",
        "web_search_notice": "🌐 الإجابة دي من بحث حي على الإنترنت (الداتا المحلية ملقتش تطابق قوي). تأكدي من المصدر الرسمي.",
        "common_pitfall_label": "أشهر سبب مشاكل",
    },
}

# ── Theme + RTL-aware CSS ───────────────────────────────────────────────────
lang = st.session_state.get("lang", "ar")
direction = "rtl" if lang == "ar" else "ltr"
align = "right" if lang == "ar" else "left"

THEME_CSS = f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Cairo:wght@600;700;800&family=Tajawal:wght@400;500;700&family=IBM+Plex+Mono:wght@500&display=swap');

:root {{
    /* Exact palette from the EGY-GovGenie presentation deck:
       dark navy background, gold/yellow top accent, blue + purple card
       colors, cyan + green + coral used across module/agent cards. */
    --gg-navy: #0B1F33; --gg-navy-deep: #071626; --gg-blue: #5B9BEA;
    --gg-blue-light: #EAF3FA; --gg-gold: #F2C94C; --gg-white: #FFFFFF;
    --gg-ink: #1F2A37; --gg-muted: #5B6B7A;
    --gg-purple: #B19CD9; --gg-purple-light: #F1ECFA;
    --gg-cyan: #4DD9EC; --gg-green: #4CD97B; --gg-coral: #F2777A;
}}

html, body, [class*="css"] {{ font-family: 'Tajawal', 'Cairo', sans-serif; color: var(--gg-ink); }}
[data-testid="stIconMaterial"],
[class*="material-symbols"],
[class*="material-icons"] {{
    font-family: 'Material Symbols Outlined', 'Material Icons' !important;
}}

[data-testid="stAppViewContainer"] {{ background: var(--gg-blue-light); direction: {direction}; text-align: {align}; }}
[data-testid="stSidebar"] {{
    background: linear-gradient(180deg, var(--gg-navy) 0%, var(--gg-navy-deep) 100%);
    border-{'left' if lang=='ar' else 'right'}: 3px solid var(--gg-gold);
}}
[data-testid="stSidebar"] * {{ color: var(--gg-white) !important; }}
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] label,
[data-testid="stSidebar"] div.stMarkdown,
[data-testid="stSidebar"] span:not([class*="material"]) {{ font-family: 'Tajawal', sans-serif; }}

.gg-hero {{
    background:
        repeating-linear-gradient(115deg, rgba(242,201,76,0.10) 0px, rgba(242,201,76,0.10) 1px, transparent 1px, transparent 14px),
        repeating-linear-gradient(25deg, rgba(91,155,234,0.08) 0px, rgba(91,155,234,0.08) 1px, transparent 1px, transparent 14px),
        var(--gg-navy);
    border-radius: 12px; padding: 2rem; margin-bottom: 1.2rem;
    border-bottom: 4px solid var(--gg-gold); text-align: center;
}}
.gg-hero h1 {{ font-family: 'Cairo', sans-serif; font-weight: 800; color: var(--gg-white) !important; margin: 0; font-size: 1.7rem; }}
.gg-hero p {{ color: #D8E6F0; margin-top: 0.4rem; }}

.gg-landing {{
    background:
        repeating-linear-gradient(115deg, rgba(242,201,76,0.10) 0px, rgba(242,201,76,0.10) 1px, transparent 1px, transparent 14px),
        repeating-linear-gradient(25deg, rgba(91,155,234,0.08) 0px, rgba(91,155,234,0.08) 1px, transparent 1px, transparent 14px),
        var(--gg-navy);
    border-radius: 16px; padding: 4rem 2rem; margin: 3rem auto; max-width: 720px;
    border-bottom: 5px solid var(--gg-gold); text-align: center;
}}
.gg-landing .gg-emblem {{
    width:84px; height:84px; margin:0 auto 1.2rem auto; border-radius:50%;
    background:var(--gg-navy); border:3px solid var(--gg-gold); display:flex; align-items:center;
    justify-content:center; font-size:40px;
}}
.gg-landing h1 {{ font-family: 'Cairo', sans-serif; font-weight: 800; color: var(--gg-white) !important; margin: 0; font-size: 2.4rem; }}
.gg-landing p {{ color: #D8E6F0; margin: 1rem 0 0.5rem 0; font-size: 1.05rem; line-height: 1.7; }}
.gg-landing, .gg-landing h1, .gg-landing p, .gg-hero, .gg-hero h1, .gg-hero p {{
    text-align: center !important;
}}

.gg-howitworks-label {{
    text-align: center; font-family: 'Cairo', sans-serif; font-weight: 700;
    letter-spacing: 0.1em; font-size: 0.85rem; color: var(--gg-muted);
    margin: 1.5rem 0 1rem 0;
}}
.gg-step-card {{
    background: var(--gg-white); border: 1px solid #D7E3EC; border-radius: 12px;
    padding: 1.6rem 1.2rem; text-align: center !important; height: 100%;
}}
.gg-step-num {{
    width: 42px; height: 42px; border-radius: 50%; background: var(--gg-blue-light);
    color: var(--gg-navy); font-family: 'Cairo', sans-serif; font-weight: 800; font-size: 1.1rem;
    display: flex; align-items: center; justify-content: center; margin: 0 auto 0.8rem auto;
}}
.gg-step-title {{ font-family: 'Cairo', sans-serif; font-weight: 700; color: var(--gg-navy); font-size: 1.05rem; margin-bottom: 0.3rem; }}
.gg-step-sub {{ color: var(--gg-muted); font-size: 0.88rem; }}

h1, h2, h3 {{ font-family: 'Cairo', sans-serif !important; color: var(--gg-navy) !important; }}

.stButton>button, .stFormSubmitButton>button {{
    background: var(--gg-blue) !important; color: var(--gg-white) !important; border: none !important;
    border-radius: 8px !important; font-family: 'Cairo', sans-serif !important; font-weight: 700 !important;
}}
.stButton>button:hover {{ background: var(--gg-navy) !important; }}

[data-testid="stForm"] {{
    background: var(--gg-white); border: 1px solid #D7E3EC; border-top: 3px solid var(--gg-gold);
    border-radius: 10px; padding: 1.6rem;
}}

.stTabs [data-baseweb="tab-list"] {{ gap: 4px; border-bottom: 2px solid #D7E3EC; }}
.stTabs [data-baseweb="tab"] {{ font-family: 'Cairo', sans-serif; font-weight: 600; color: var(--gg-muted); }}
.stTabs [aria-selected="true"] {{ color: var(--gg-navy) !important; border-bottom: 3px solid var(--gg-gold) !important; }}

/* Fix list indentation/markers direction to match RTL/LTR content */
.stMarkdown ul, .stMarkdown ol {{
    direction: {direction};
    text-align: {align};
    padding-{'right' if lang=='ar' else 'left'}: 1.6rem;
    padding-{'left' if lang=='ar' else 'right'}: 0;
}}
.stMarkdown li {{
    direction: {direction};
    text-align: {align};
}}
.stMarkdown p, .stMarkdown h1, .stMarkdown h2, .stMarkdown h3, .stMarkdown h4 {{
    direction: {direction};
    text-align: {align};
}}
.stMarkdown ol {{ list-style-position: {'inside' if lang=='ar' else 'outside'}; }}
.stMarkdown ul {{ list-style-position: {'inside' if lang=='ar' else 'outside'}; }}

[data-testid="stChatMessage"] {{ border-radius: 12px; }}
[data-testid="stAlert"] {{ border-radius: 8px !important; font-family: 'Tajawal', sans-serif !important; }}
[data-testid="stExpander"] {{ border: 1px solid #D7E3EC !important; border-radius: 8px !important; }}
.gg-mono {{ font-family: 'IBM Plex Mono', monospace; background: var(--gg-blue-light); padding: 2px 8px; border-radius: 4px; color: var(--gg-navy); }}

/* Sidebar nav radio list — one item per row, evenly spaced, no wrapping */
[data-testid="stSidebar"] [data-testid="stRadio"] > div {{
    flex-direction: column !important;
    gap: 0.35rem !important;
}}
[data-testid="stSidebar"] [data-testid="stRadio"] label {{
    width: 100%;
    padding: 0.4rem 0.2rem;
    white-space: nowrap;
}}

/* Recolor Streamlit's built-in radio/checkbox accent (default red) —
   scoped tightly to the indicator SVG only, so labels/icons/text are
   never touched. The primaryColor in .streamlit/config.toml is the
   real fix; everything below is just a safety-net for when that file
   isn't picked up (wrong location / stale cache). */
[data-testid="stRadio"] label span[data-checked="true"],
[data-testid="stCheckbox"] span[data-checked="true"] {{
    background-color: var(--gg-blue) !important;
    border-color: var(--gg-blue) !important;
}}
[data-baseweb="radio"] svg,
[data-baseweb="checkbox"] svg {{ fill: var(--gg-blue) !important; }}

/* Last-resort fallback: rotates whatever red is being rendered
   (Streamlit's default #FF4B4B) toward our blue, using filter instead
   of a specific selector — works even if internal class/DOM names
   differ across Streamlit versions and the rules above miss it. */
[data-testid="stRadio"] [role="radio"],
[data-testid="stRadio"] [aria-checked="true"],
[data-testid="stCheckbox"] [aria-checked="true"] {{
    filter: hue-rotate(213deg) saturate(1.15) !important;
}}
::selection {{ background: var(--gg-gold); color: var(--gg-white); }}


/* DS Insight badges — matches deck's "Data Science Intelligence" slide:
   Module A (Complexity Score) = blue, Module B (Rejection Prediction) = purple */
.gg-insight-box {{
    border-radius: 10px; padding: 0.9rem 1.1rem; margin-bottom: 0.5rem;
    border: 1px solid #D7E3EC;
}}
.gg-insight-box.complexity {{ background: var(--gg-blue-light); border-{'right' if lang=='ar' else 'left'}: 4px solid var(--gg-blue); }}
.gg-insight-box.rejection {{ background: var(--gg-purple-light); border-{'right' if lang=='ar' else 'left'}: 4px solid var(--gg-purple); }}
.gg-insight-label {{ font-family: 'Cairo', sans-serif; font-weight: 700; font-size: 0.85rem; color: var(--gg-muted); margin-bottom: 0.2rem; }}
.gg-insight-value {{ font-family: 'Cairo', sans-serif; font-weight: 800; font-size: 1.25rem; }}
.gg-insight-box.complexity .gg-insight-value {{ color: var(--gg-navy); }}
.gg-insight-box.rejection .gg-insight-value {{ color: var(--gg-purple); }}
.gg-insight-sub {{ font-size: 0.78rem; color: var(--gg-muted); margin-top: 0.3rem; }}
</style>
"""
st.markdown(THEME_CSS, unsafe_allow_html=True)

t = COPY[lang]


# ── DS Insights renderer (Complexity + Rejection) ──────────────────────────
def _level_label(score: float, t: dict) -> str:
    if score < 0.34:
        return t["level_low"]
    elif score < 0.67:
        return t["level_medium"]
    return t["level_high"]


def render_ds_insights(data: dict, t: dict) -> None:
    """
    Renders the complexity_score / rejection_risk / avg_processing_days
    from a result dict (from GuidanceService.process_request) as two
    clearly labeled colored boxes, plus a web-search notice when relevant.
    Silently does nothing if no DS insight data is present.
    """
    complexity = data.get("complexity_score")
    risk = data.get("rejection_risk")
    days = data.get("avg_processing_days")
    reason = data.get("common_rejection_reason")

    if complexity is None and risk is None:
        return

    col1, col2 = st.columns(2)

    with col1:
        if complexity is not None:
            pct = round(complexity * 100)
            level = _level_label(complexity, t)
            days_part = f" · {days} {t['days_unit']}" if days is not None else ""
            st.markdown(
                f"""
                <div class="gg-insight-box complexity">
                    <div class="gg-insight-label">{t['complexity_label']}</div>
                    <div class="gg-insight-value">{level} · {pct}%</div>
                    <div class="gg-insight-sub">{t['processing_days_label']}{days_part}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    with col2:
        if risk is not None:
            pct = round(risk * 100)
            level = _level_label(risk, t)
            st.markdown(
                f"""
                <div class="gg-insight-box rejection">
                    <div class="gg-insight-label">{t['rejection_label']}</div>
                    <div class="gg-insight-value">{level} · {pct}%</div>
                    <div class="gg-insight-sub">{t['rejection_disclaimer']}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
            if reason:
                st.caption(f"**{t['common_pitfall_label']}:** {reason}")

    if data.get("used_web_search"):
        st.info(t["web_search_notice"])


# ── Load services once ──────────────────────────────────────────────────────
@st.cache_resource
def load_services():
    return GuidanceService(), DocumentService()

guidance_svc, document_svc = load_services()

# ── Sidebar: brand + language (always visible) ─────────────────────────────
st.sidebar.markdown(
    """
    <div style="display:flex; flex-direction:column; align-items:center; justify-content:center;
        text-align:center; padding: 0.5rem 0 1rem 0; width:100%;">
        <div style="width:64px; height:64px; margin:0 auto 0.6rem auto; border-radius:50%;
            background:#0B1F33; border:3px solid #F2C94C; display:flex; align-items:center;
            justify-content:center; font-size:28px;">🏛️</div>
        <div style="font-family:'Cairo', sans-serif; font-weight:800; font-size:1.3rem;">EGY-GovGenie</div>
        <div style="font-size:0.8rem; opacity:0.85;">""" + t["brand_sub"] + """</div>
    </div>
    <hr style="border-color:#F2C94C; opacity:0.4;">
    """,
    unsafe_allow_html=True,
)

new_lang = st.sidebar.radio("Language / اللغة", ["ar", "en"], index=0 if lang == "ar" else 1, horizontal=True)
if new_lang != lang:
    st.session_state["lang"] = new_lang
    st.rerun()

if "started" not in st.session_state:
    st.session_state.started = False

# ── HOME (landing) — shown until the citizen clicks Start ──────────────────
if not st.session_state.started:
    st.markdown(
        f"""
        <div class="gg-landing">
            <div class="gg-emblem">🏛️</div>
            <h1>{t['home_title']}</h1>
            <p>{t['home_sub']}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(f'<div class="gg-howitworks-label">{t["how_it_works"]}</div>', unsafe_allow_html=True)
    steps = [
        ("1", t["step1_title"], t["step1_sub"]),
        ("2", t["step2_title"], t["step2_sub"]),
        ("3", t["step3_title"], t["step3_sub"]),
    ]
    step_cols = st.columns(3)
    for col, (num, title, sub) in zip(step_cols, steps):
        with col:
            st.markdown(
                f"""
                <div class="gg-step-card">
                    <div class="gg-step-num">{num}</div>
                    <div class="gg-step-title">{title}</div>
                    <div class="gg-step-sub">{sub}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown("<div style='height:1.5rem'></div>", unsafe_allow_html=True)
    col1, col2, col3 = st.columns([1, 1, 1])
    with col2:
        if st.button(t["start_btn"], use_container_width=True, type="primary"):
            st.session_state.started = True
            st.rerun()
    st.stop()

# ── Sidebar nav (unlocked after Start) ──────────────────────────────────────
if st.sidebar.button(t["back_home"], use_container_width=True):
    st.session_state.started = False
    st.rerun()

page = st.sidebar.radio(
    "Navigate",
    [t["nav_assistant"], t["nav_guidance"], t["nav_checkdocs"]],
    label_visibility="collapsed",
)

with st.sidebar.expander(t["profile"]):
    p_name = st.text_input(t["name"], key="p_name")
    p_gov = st.selectbox(
        t["gov"],
        ["Cairo", "Alexandria", "Giza", "Luxor", "Aswan", "Port Said", "Suez", "Mansoura", "Tanta", "Other"],
        key="p_gov",
    )
    p_docs = st.multiselect(
        t["docs_have"],
        ["national_id", "tax_registration_certificate", "commercial_register",
         "birth_certificate", "passport", "bank_account_statement",
         "recent_photos", "marriage_certificate"],
        key="p_docs",
    )
    p_biz = st.text_input(t["biz"], key="p_biz")

# ── Page: AI Assistant (chat) ───────────────────────────────────────────────
if page == t["nav_assistant"]:
    if "messages" not in st.session_state:
        st.session_state.messages = []

    if not st.session_state.messages:
        st.markdown(
            f"""<div class="gg-hero"><h1>🏛️ {t['welcome_title']}</h1><p>{t['welcome_sub']}</p></div>""",
            unsafe_allow_html=True,
        )
        cols = st.columns(len(t["examples"]))
        clicked_example = None
        for col, example in zip(cols, t["examples"]):
            if col.button(example, use_container_width=True):
                clicked_example = example
    else:
        clicked_example = None

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"], avatar="🏛️" if msg["role"] == "assistant" else None):
            st.markdown(msg["content"])
            extra = msg.get("extra", {})
            if msg["role"] == "assistant":
                render_ds_insights(extra, t)
            if extra.get("required_docs"):
                with st.expander(t["docs_needed"]):
                    for doc in extra["required_docs"]:
                        icon = "✅" if doc not in extra.get("missing_docs", []) else "❌"
                        st.markdown(f"{icon} {doc.replace('_', ' ').title()}")
                    if extra.get("missing_docs"):
                        st.error(f"{len(extra['missing_docs'])} {t['missing']}")
                    else:
                        st.success(t["complete"])
            if extra.get("sources"):
                with st.expander(t["sources"]):
                    for src in extra["sources"]:
                        st.caption(f"• {src.get('source', 'unknown')}")

    user_input = st.chat_input(t["chat_placeholder"]) or clicked_example

    if user_input:
        st.session_state.messages.append({"role": "user", "content": user_input})
        with st.chat_message("user"):
            st.markdown(user_input)

        citizen = CitizenProfile(
            citizen_id="streamlit_user", name=p_name or "Citizen", location=p_gov,
            language=lang, existing_docs=p_docs, business_type=p_biz or None,
        )

        with st.chat_message("assistant", avatar="🏛️"):
            with st.spinner(t["thinking"]):
                result = guidance_svc.process_request(citizen_request=user_input, citizen=citizen)

            content = result.get("guidance_plan", "")
            if result.get("errors"):
                st.warning("⚠️ " + "; ".join(result["errors"]))
            st.markdown(content)

            extra = {
                "required_docs": result.get("required_docs", []),
                "missing_docs": result.get("missing_docs", []),
                "sources": result.get("sources", []),
                "complexity_score": result.get("complexity_score"),
                "avg_processing_days": result.get("avg_processing_days"),
                "rejection_risk": result.get("rejection_risk"),
                "common_rejection_reason": result.get("common_rejection_reason"),
                "used_web_search": result.get("used_web_search", False),
            }

            render_ds_insights(extra, t)

            if extra["required_docs"]:
                with st.expander(t["docs_needed"]):
                    for doc in extra["required_docs"]:
                        icon = "✅" if doc not in extra["missing_docs"] else "❌"
                        st.markdown(f"{icon} {doc.replace('_', ' ').title()}")
                    if extra["missing_docs"]:
                        st.error(f"{len(extra['missing_docs'])} {t['missing']}")
                    else:
                        st.success(t["complete"])
            if extra["sources"]:
                with st.expander(t["sources"]):
                    for src in extra["sources"]:
                        st.caption(f"• {src.get('source', 'unknown')}")

        st.session_state.messages.append({"role": "assistant", "content": content, "extra": extra})
        st.rerun()

# ── Page: Guidance Plan (structured form, original design) ─────────────────
elif page == t["nav_guidance"]:
    st.markdown(f"""<div class="gg-hero"><h1>{t['guidance_title']}</h1><p>{t['guidance_sub']}</p></div>""",
                unsafe_allow_html=True)

    with st.form("guidance_form"):
        col1, col2 = st.columns(2)
        with col1:
            g_name = st.text_input(t["name"], placeholder="Ahmed Hassan")
            g_gov = st.selectbox(
                t["gov"],
                ["Cairo", "Alexandria", "Giza", "Luxor", "Aswan", "Port Said", "Suez", "Mansoura", "Tanta", "Other"],
            )
        with col2:
            g_docs = st.multiselect(
                t["docs_have"],
                ["national_id", "tax_registration_certificate", "commercial_register",
                 "birth_certificate", "passport", "bank_account_statement",
                 "recent_photos", "marriage_certificate"],
            )
            g_biz = st.text_input(t["biz"], placeholder="import, retail, tech...")

        g_request = st.text_area(t["request_label"], placeholder=t["request_ph"], height=100)
        g_submitted = st.form_submit_button(t["submit_guidance"], type="primary")

    if g_submitted and g_request:
        citizen = CitizenProfile(
            citizen_id="streamlit_user", name=g_name or "Citizen", location=g_gov,
            language=lang, existing_docs=g_docs, business_type=g_biz or None,
        )
        with st.spinner(t["thinking"]):
            result = guidance_svc.process_request(citizen_request=g_request, citizen=citizen)

        if result.get("errors"):
            st.warning("⚠️ " + "; ".join(result["errors"]))
        service_display_name = get_service_name(result["service"], arabic=(lang == "ar"))
        st.success(f"✅ {t['service_identified']}: **{service_display_name}**")

        render_ds_insights(result, t)

        tab1, tab2, tab3 = st.tabs([t["tab_plan"], t["tab_docs"], t["tab_alerts"]])

        with tab1:
            st.markdown(result["guidance_plan"])
            if result.get("sources"):
                with st.expander(t["sources"]):
                    for src in result["sources"]:
                        st.caption(f"• {src.get('source', 'unknown')}")

        with tab2:
            col_a, col_b = st.columns(2)
            with col_a:
                st.markdown(f"**{t['required_docs_h']}**")
                for doc in result.get("required_docs", []):
                    icon = "✅" if doc not in result.get("missing_docs", []) else "❌"
                    st.markdown(f"{icon} {doc.replace('_', ' ').title()}")
            with col_b:
                if result.get("missing_docs"):
                    st.error(f"**{len(result['missing_docs'])} {t['missing_h']}**")
            st.markdown("---")
            st.markdown(result.get("document_guidance", ""))

        with tab3:
            st.info(result.get("alert_message", t["no_alerts"]))
            if result.get("application_id"):
                st.markdown(
                    f'{t["app_id_label"]}: <span class="gg-mono">{result["application_id"]}</span>',
                    unsafe_allow_html=True,
                )
                st.caption(f"Deadline: {result.get('deadline', 'Not set')}")

    elif g_submitted:
        st.warning(t["empty_request_warn"])

# ── Page: Check Documents (standalone checklist) ────────────────────────────
elif page == t["nav_checkdocs"]:
    st.markdown(f"""<div class="gg-hero"><h1>{t['checkdocs_title']}</h1><p>{t['checkdocs_sub']}</p></div>""",
                unsafe_allow_html=True)

    services = document_svc.list_services()

    with st.form("checkdocs_form"):
        col1, col2 = st.columns(2)
        with col1:
            selected_service = st.selectbox(
                t["select_service"], services,
                format_func=lambda sid: get_service_name(sid, arabic=(lang == "ar")),
            )
            existing = st.multiselect(
                t["docs_have"],
                ["national_id", "tax_registration_certificate", "commercial_register",
                 "birth_certificate", "passport", "bank_account_statement",
                 "recent_photos", "marriage_certificate", "import_export_card"],
                key="check_existing",
            )
        with col2:
            cd_location = st.text_input(t["location_label"], "Cairo")

        cd_submitted = st.form_submit_button(t["check_btn"], type="primary")

    if cd_submitted:
        with st.spinner(t["thinking"]):
            result = document_svc.check_documents(
                service=selected_service, existing=existing,
                location=cd_location, language=lang,
            )

        col1, col2 = st.columns(2)
        with col1:
            st.markdown(f"**{t['all_required_h']}**")
            for doc in result["required_docs"]:
                icon = "✅" if doc not in result["missing_docs"] else "❌"
                st.markdown(f"{icon} {doc.replace('_', ' ').title()}")
        with col2:
            if result["missing_docs"]:
                st.error(f"{t['missing']}: {len(result['missing_docs'])}")
            else:
                st.success(t["have_all"])

        st.markdown("---")
        st.markdown(result["document_guidance"])
