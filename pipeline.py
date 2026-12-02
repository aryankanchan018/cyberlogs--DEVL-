"""
pipeline.py
===========
Orchestrator — runs all modules in sequence.

Usage:
    from pipeline import run_pipeline
    result = run_pipeline()

Or from the command line:
    python pipeline.py
"""

from ingestion.loader       import load_all_from_dir
from normalization.normalizer import normalize_all
from normalization.integrator import integrate
from data_quality.checker   import check_all, quality_summary
from correlation.engine     import run_all_rules
from scoring.scorer         import score_all
from database.store         import (save_raw_logs, save_normalized_events,
                                    save_incidents, clear_all, get_backend_status)
from datasets.generate      import generate_datasets
from config                 import CORRELATION_WINDOW_MINUTES


def run_pipeline(
    data_dir: str = "datasets",
    regenerate: bool = False,
    clear_db: bool = False,
    window_min: int = CORRELATION_WINDOW_MINUTES,
) -> dict:
    """
    Full pipeline:
      1. Generate datasets (if needed)
      2. Ingest raw logs
      3. Normalize
      4. Quality check
      5. Integrate
      6. Correlate
      7. Score
      8. Store
    Returns a result dict with all intermediate data.
    """
    print("\n=== CyberLog Pipeline ===")

    if regenerate:
        print("[1] Generating synthetic datasets...")
        generate_datasets(data_dir)

    if clear_db:
        print("[*] Clearing previous data...")
        clear_all()

    # ── Stage 1: Ingest ───────────────────────────────────────────────────────
    print("[2] Ingesting raw logs...")
    raw_dict = load_all_from_dir(data_dir)
    for src, df in raw_dict.items():
        print(f"    {src}: {len(df)} rows")

    # ── Stage 2: Normalize ────────────────────────────────────────────────────
    print("[3] Normalizing...")
    normalized_dict = normalize_all(raw_dict)

    # ── Stage 3: Quality check ────────────────────────────────────────────────
    print("[4] Running quality checks...")
    clean_dict, rejected_dict = check_all(normalized_dict)
    summary = quality_summary(clean_dict, rejected_dict)
    print(summary.to_string(index=False))

    # ── Stage 4: Integrate ────────────────────────────────────────────────────
    print("[5] Integrating events...")
    unified_df = integrate(clean_dict)
    print(f"    Unified events: {len(unified_df)}")

    # ── Stage 5: Correlate ────────────────────────────────────────────────────
    print(f"[6] Running correlation rules (window={window_min}min)...")
    incidents = run_all_rules(unified_df, window_min)
    print(f"    Incidents found: {len(incidents)}")

    # ── Stage 6: Score ────────────────────────────────────────────────────────
    print("[7] Scoring incidents...")
    incidents = score_all(incidents)
    for inc in incidents:
        print(f"    [{inc['priority']:8s}] score={inc['score']:3d}  {inc['rule']}")

    # ── Stage 7: Store ────────────────────────────────────────────────────────
    print("[8] Storing results...")
    status = get_backend_status()
    print(f"    Backend: {status['backend']}")
    save_raw_logs(raw_dict)
    save_normalized_events(unified_df)
    save_incidents(incidents)

    print("=== Pipeline complete ===\n")

    return {
        "raw_dict":       raw_dict,
        "normalized_dict": normalized_dict,
        "clean_dict":     clean_dict,
        "rejected_dict":  rejected_dict,
        "quality_summary": summary,
        "unified_df":     unified_df,
        "incidents":      incidents,
        "backend_status": status,
    }


if __name__ == "__main__":
    run_pipeline(regenerate=True, clear_db=True)
