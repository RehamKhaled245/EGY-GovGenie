import os
import json
import shutil
import pandas as pd

src_dir = r"C:\Users\AGN\Downloads\Telegram Desktop\Egy_GovGenie_Full_Project\egy_govgenie_project\04_processed_output"
out_dir = os.path.join(src_dir, "fixed")
os.makedirs(out_dir, exist_ok=True)

files = [f for f in os.listdir(src_dir) if os.path.isfile(os.path.join(src_dir, f))]

for f in files:
    path = os.path.join(src_dir, f)

    with open(path, "rb") as fh:
        head = fh.read(4)

    # ملف Parquet (بيبدأ دايمًا بالتوقيع PAR1)
    if head == b"PAR1":
        dest = os.path.join(out_dir, "egy_govgenie_unified_services.parquet")
        shutil.copy(path, dest)
        print(f"[Parquet]  {f}  ->  egy_govgenie_unified_services.parquet")
        # نحول نفس الملف لـ CSV كمان عشان الكود يقراه بسهولة
        df = pd.read_parquet(dest)
        df.to_csv(os.path.join(out_dir, "egy_govgenie_unified_services.csv"),
                   index=False, encoding="utf-8-sig")
        print(f"           +  اتحول لـ egy_govgenie_unified_services.csv ({len(df)} صف)")
        continue

    # نجرب نقراه كـ JSON
    try:
        with open(path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        if "dataset_name" in data or "data_dictionary" in data:
            dest = os.path.join(out_dir, "egy_govgenie_metadata.json")
            shutil.copy(path, dest)
            print(f"[JSON]     {f}  ->  egy_govgenie_metadata.json")
            continue
    except Exception:
        pass

    # نجرب نقراه كـ CSV ونتعرف عليه من أسماء الأعمدة
    try:
        df = pd.read_csv(path, nrows=3, encoding="utf-8-sig")
        cols = set(df.columns)
        if "faq_id" in cols and "rag_context_text" in cols:
            dest = os.path.join(out_dir, "egy_govgenie_faq_embedding_docs.csv")
            shutil.copy(path, dest)
            print(f"[CSV FAQ]  {f}  ->  egy_govgenie_faq_embedding_docs.csv")
        elif "service_id" in cols and "ministry_id" in cols:
            dest = os.path.join(out_dir, "egy_govgenie_unified_services.csv")
            shutil.copy(path, dest)
            print(f"[CSV SVC]  {f}  ->  egy_govgenie_unified_services.csv")
        else:
            print(f"[?]        {f}  ->  محتوى غير معروف، أعمدته: {list(cols)[:5]}")
    except Exception as e:
        print(f"[تخطي]     {f}  ->  {e}")

print("\n✅ خلصت. الملفات المصححة موجودة في:", out_dir)