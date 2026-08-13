from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any, Dict, List

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from configs.schema.a_share_v5 import A_SHARE_SCHEMA
from esg_selective_mineru.extractor import _align_result_to_target_year, write_csv
from esg_selective_mineru.io_utils import read_json, write_json
from esg_selective_mineru.quality import enrich_results


def _restore_quantitative_matches(rows: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    restored: List[Dict[str, Any]] = []
    for row in rows:
        item = dict(row)
        if (
            not item.get("matched")
            and str(item.get("indicator_type") or "").lower() in {"quantitative", "定量", "hybrid", "混合"}
            and str(item.get("value") or "").strip()
            and str(item.get("year") or "").strip()
            and str(item.get("evidence") or "").strip()
            and str(item.get("reason") or "").strip()
        ):
            item["matched"] = True
            item["quality_warnings"] = []
        restored.append(item)
    return restored


def _update_summary(job_dir: Path, rows: List[Dict[str, Any]]) -> None:
    summary_path = job_dir / "extraction_summary.json"
    summary = read_json(summary_path) if summary_path.exists() else {}
    if not isinstance(summary, dict):
        summary = {}
    summary.update({
        "fields": len(rows),
        "matched": sum(1 for row in rows if row.get("matched")),
        "weak_evidence": sum(1 for row in rows if int(row.get("evidence_score") or 0) < 50),
        "quality_warnings": sum(len(row.get("quality_warnings") or []) for row in rows),
    })
    write_json(summary_path, summary)

    run_summary_path = job_dir / "run_summary.json"
    if run_summary_path.exists():
        run_summary = read_json(run_summary_path)
        if isinstance(run_summary, dict) and isinstance(run_summary.get("extraction"), dict):
            run_summary["extraction"].update({
                "fields": summary["fields"],
                "matched": summary["matched"],
                "weak_evidence": summary["weak_evidence"],
                "quality_warnings": summary["quality_warnings"],
            })
            write_json(run_summary_path, run_summary)


def refresh_job(job_dir: Path, target_year: str) -> Dict[str, Any]:
    results_path = job_dir / "extraction_results.json"
    rows = read_json(results_path)
    if not isinstance(rows, list):
        raise ValueError(f"Expected list in {results_path}")
    fields = list(A_SHARE_SCHEMA.values())
    field_by_key = {str(field.get("field_key") or ""): field for field in fields}
    contexts_path = job_dir / "field_contexts.json"
    contexts = read_json(contexts_path) if contexts_path.exists() else {}
    if not isinstance(contexts, dict):
        contexts = {}
    aligned_rows: List[Dict[str, Any]] = []
    for row in rows:
        item = dict(row)
        field = field_by_key.get(str(item.get("field_key") or ""))
        if field:
            item = _align_result_to_target_year(item, field, contexts, target_year)
        aligned_rows.append(item)
    refreshed = enrich_results(
        _restore_quantitative_matches(aligned_rows),
        target_year=target_year,
        fields=fields,
    )
    write_json(results_path, refreshed)
    write_csv(job_dir / "extraction_results.csv", refreshed)
    _update_summary(job_dir, refreshed)
    return {
        "fields": len(refreshed),
        "matched": sum(1 for row in refreshed if row.get("matched")),
        "weak_evidence": sum(1 for row in refreshed if int(row.get("evidence_score") or 0) < 50),
        "quality_warnings": sum(len(row.get("quality_warnings") or []) for row in refreshed),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Refresh extraction quality fields for an existing API job.")
    parser.add_argument("job_dir", type=Path)
    parser.add_argument("--target-year", default="2024")
    args = parser.parse_args()
    print(refresh_job(args.job_dir, args.target_year))


if __name__ == "__main__":
    main()
