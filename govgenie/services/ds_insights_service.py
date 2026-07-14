"""
DS Insights Service
--------------------
نقطة الاتصال الرسمية بين فريق الـ Data Science وفريق الـ Agents.
أي Agent (GPGA / DMA / PFA) يقدر ينادي get_ds_insights(service_id)
ويستلم DSInsights object بنفس الشكل المتفق عليه في shared/schemas/contract.py.
"""
import re
import pandas as pd
from shared.schemas.contract import DSInsights

_CSV_PATH = 'data/processed/ds_outputs/egy_govgenie_unified_services.csv'
_df = pd.read_csv(_CSV_PATH)


def get_ds_insights(service_id: str) -> "DSInsights | None":
    """
    بيرجع DSInsights object (Pydantic model) لخدمة معينة عن طريق service_id.
    بيرجع None لو الـ service_id مش موجود.

    ملحوظة: rejection_risk, missing_doc_flags, common_rejection_reason
    مش موجودين في داتا الـ DS الحالية (egy_govgenie_unified_services.csv)،
    فبيتحسبوا بـ heuristic بسيط لحد ما تتوفر داتا تاريخية حقيقية.
    """
    row = _df[_df['service_id'] == service_id]
    if row.empty:
        return None
    row = row.iloc[0]

    complexity = float(row['service_complexity_score'])
    num_docs = int(row['required_document_count'])
    is_digital = bool(row['is_fully_digital'])

    # --- Heuristic لـ rejection_risk (لحد ما تتوفر داتا تاريخية حقيقية) ---
    # المنطق: كل ما زادت المستندات المطلوبة وكانت الخدمة مش رقمية بالكامل،
    # زادت احتمالية الرفض بسبب نقص/غلط في المستندات.
    doc_risk = min(num_docs / 6.0, 1.0)          # 6 مستندات أو أكتر = أقصى خطر
    digital_penalty = 0.0 if is_digital else 0.15
    rejection_risk = round(min(0.15 + 0.4 * doc_risk + digital_penalty, 1.0), 3)

    # --- common_rejection_reason (نص عام مبني على المنطق أعلاه) ---
    if num_docs >= 4:
        reason = "Missing or incomplete required documents"
    elif not is_digital:
        reason = "In-person submission errors or incomplete forms"
    else:
        reason = None

    return DSInsights(
        service=row['service_id'],
        complexity_score=round(min(complexity, 1.0), 3),
        avg_processing_days=int(round(float(row['processing_time']))),
        num_steps=num_docs,   # تقريب: كل مستند ≈ خطوة، لحد ما يتوفر عدد خطوات حقيقي
        rejection_risk=rejection_risk,
        missing_doc_flags=[],   # لسه مفيش داتا كافية نحددها بدقة
        common_rejection_reason=reason,
    )


def search_by_name(name_fragment: str) -> list:
    """
    بيدور بالاسم (عربي أو إنجليزي) بدل الـ ID، مفيد لما الـ Agent
    عنده اسم خدمة من كلام المواطن مش الـ ID مباشرة.
    بيرجع list من DSInsights objects.
    """
    mask = (
        _df['service_name_ar'].str.contains(name_fragment, na=False) |
        _df['service_name'].str.contains(name_fragment, case=False, na=False)
    )
    matches = _df[mask]
    return [get_ds_insights(sid) for sid in matches['service_id']]


def list_all_services() -> list:
    """بيرجع كل الخدمات كـ DSInsights objects — مفيد للعرض العام."""
    return [get_ds_insights(sid) for sid in _df['service_id']]


def _make_key(service_name: str) -> str:
    """يحول اسم الخدمة الإنجليزي لـ internal key بصيغة snake_case."""
    key = service_name.lower()
    key = re.sub(r'[^a-z0-9\s]', '', key)
    key = re.sub(r'\s+', '_', key.strip())
    return key


def identify_service_from_request(citizen_request: str) -> str | None:
    """
    بتدور في طلب المواطن (عربي أو إنجليزي) وتلاقي أقرب service_id
    عن طريق مطابقة كلمات من service_name / service_name_ar
    الموجودين فعليًا في الـ CSV — من غير أي mapping ثابت في الكود.

    بتحسب عدد الكلمات المتطابقة لكل خدمة وترجع الخدمة صاحبة
    أكبر عدد تطابقات (مش أول تطابق بس)، عشان تكون أدق.

    بترجع service_id (زي 'SVC-003') أو None لو مفيش أي تطابق خالص.
    """
    request_lower = citizen_request.lower()

    ar_stopwords = {'من', 'في', 'على', 'إلى', 'أو', 'مع'}

    best_match = None
    best_match_count = 0

    for _, row in _df.iterrows():
        match_count = 0

        # كلمات عربي (كل كلمة أطول من حرفين، مستبعدين كلمات شائعة)
        ar_words = [
            w for w in row['service_name_ar'].split()
            if len(w) > 2 and w not in ar_stopwords
        ]
        for word in ar_words:
            if word in citizen_request:
                match_count += 1

        # كلمات إنجليزي (كل كلمة أطول من 3 حروف)
        en_words = re.findall(r'[a-z]+', row['service_name'].lower())
        for word in en_words:
            if len(word) > 3 and word in request_lower:
                match_count += 1

        if match_count > best_match_count:
            best_match_count = match_count
            best_match = row['service_id']

    return best_match
def get_required_documents(service_id: str) -> list[str]:
    """
    بيرجع لستة المستندات المطلوبة لخدمة معينة، مباشرة من عمود
    required_documents في الـ CSV (مفصولة بـ ';').
    بيرجع لستة فاضية لو الخدمة مش موجودة.
    """
    row = _df[_df['service_id'] == service_id]
    if row.empty:
        return []
    raw = row.iloc[0]['required_documents']
    if pd.isna(raw):
        return []
    return [doc.strip() for doc in str(raw).split(';') if doc.strip()]
def get_service_name(service_id: str, arabic: bool = False) -> str:
    """بيرجع اسم الخدمة (عربي أو إنجليزي) من الـ service_id."""
    row = _df[_df['service_id'] == service_id]
    if row.empty:
        return service_id
    return row.iloc[0]['service_name_ar'] if arabic else row.iloc[0]['service_name']