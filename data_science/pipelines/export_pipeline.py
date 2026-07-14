"""
DS Export Pipeline
══════════════════
The Data Science team runs this after training their models.
It takes model predictions for a given service and writes them
as a JSON file that the GenAI team reads.

Output path: data/processed/ds_outputs/<service_name>.json

Usage:
    python -m data_science.pipelines.export_pipeline --service start_import_business
"""
import json
import argparse
from pathlib import Path
from shared.schemas.contract import DSInsights
from govgenie.config.settings import settings  # shared settings


def export_insights(insights: DSInsights) -> Path:
    """Validate and write DSInsights to the shared output folder."""
    output_dir = Path(settings.ds_output_path)
    output_dir.mkdir(parents=True, exist_ok=True)

    output_path = output_dir / f"{insights.service}.json"
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(insights.model_dump(), f, ensure_ascii=False, indent=2)

    print(f"✅ Exported DS insights → {output_path}")
    return output_path


def load_insights(service: str) -> DSInsights:
    """GenAI team calls this to load DS outputs."""
    path = Path(settings.ds_output_path) / f"{service}.json"
    if not path.exists():
        raise FileNotFoundError(
            f"No DS output found for service '{service}'.\n"
            f"Expected at: {path}\n"
            f"Ask the DS team to run export_pipeline.py for this service."
        )
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return DSInsights(**data)


# ── Example / test run ────────────────────────────────
if __name__ == "__main__":
    # This is what DS team runs after their models produce results
    mock_insights = DSInsights(
        service="start_import_business",
        complexity_score=0.72,
        avg_processing_days=21,
        num_steps=8,
        rejection_risk=0.35,
        missing_doc_flags=["tax_id", "import_license"],
        common_rejection_reason="Missing Tax Registration Certificate"
    )
    export_insights(mock_insights)
