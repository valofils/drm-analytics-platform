"""
drm-analytics-platform — pipeline runner
Executes all analytical modules in sequence.
Run: python main.py
"""

import sys
import time


MODULES = [
    ("01 — Hazard exposure index",       "01_hazard_exposure.hazard_index"),
    ("02 — Vulnerability index",          "02_vulnerability.vulnerability_index"),
    ("03 — Composite risk scoring",       "03_risk_analysis.risk_matrix"),
    ("04 — Anticipatory action triggers", "04_anticipatory_action.trigger_thresholds"),
    ("05 — Decision-support report",      "05_decision_support.situation_report"),
]


def run_module(label: str, module_path: str) -> bool:
    print(f"\n{'='*60}")
    print(f"  {label}")
    print(f"{'='*60}")
    try:
        import importlib
        mod = importlib.import_module(module_path)
        if hasattr(mod, "run"):
            mod.run()
        else:
            print(f"  [skip] No run() function found in {module_path}")
        return True
    except Exception as exc:
        print(f"  [ERROR] {exc}")
        return False


def main():
    print("\nDRM Analytics Platform — full pipeline")
    print(f"Started: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    results = {}
    for label, path in MODULES:
        results[label] = run_module(label, path)

    print(f"\n{'='*60}")
    print("  Pipeline summary")
    print(f"{'='*60}")
    for label, ok in results.items():
        status = "OK" if ok else "FAILED"
        print(f"  [{status}]  {label}")

    failed = [l for l, ok in results.items() if not ok]
    if failed:
        print(f"\n{len(failed)} module(s) failed.")
        sys.exit(1)
    else:
        print("\nAll modules completed successfully.")


if __name__ == "__main__":
    main()
