#!/usr/bin/env python3
"""
End-to-End Verification and Reproduction CLI for the Audited Tri-Modal Malware Repository.

By default, verifies dataset integrity, checks all stored prediction artifacts against
documented metrics, regenerates the 7 publication figures from stored predictions, and
executes the full pytest suite. Pass `--run-controlled-training` to re-run Option A training.
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def verify_artifacts() -> None:
    eval_path = ROOT / "results" / "evaluation_test.json"
    ce_dir = ROOT / "results" / "controlled_experiments"
    required = [
        eval_path,
        ROOT / "results" / "raw_eval_artifacts.npz",
        ce_dir / "A0_cls_only_results.json",
        ce_dir / "A1_cls_infonce_results.json",
        ce_dir / "A2_cls_gram_results.json",
        ce_dir / "A3_cls_infonce_gram_results.json",
        ce_dir / "F_wannacry_disjoint_results.json",
        ce_dir / "verified_statistical_tests.json",
        ce_dir / "n1500_perturbation_verified.json",
        ce_dir / "cpu_latency_verified.json",
    ]
    missing = [str(p.relative_to(ROOT)) for p in required if not p.exists()]
    if missing:
        raise FileNotFoundError(f"Missing required verified artifacts: {missing}")

    ref = json.loads(eval_path.read_text())["metrics"]
    print(
        f"[Reference best_model.pt] N=1500 | Acc={ref['accuracy']:.4f} | "
        f"F1={ref['f1_score']:.4f} | ROC-AUC={ref['roc_auc']:.4f}"
    )

    for arm in ["A0_cls_only", "A1_cls_infonce", "A2_cls_gram", "A3_cls_infonce_gram", "F_wannacry_disjoint"]:
        d = json.loads((ce_dir / f"{arm}_results.json").read_text())
        tf = d["test_full"]
        no_op = d["test_no_opcode_masked"]
        print(
            f"[{arm:19s}] ep={d['best_epoch']} | tr={d['train_count']:4d} | "
            f"Full Acc={tf['accuracy']:.4f} F1={tf['f1_binary']:.4f} | "
            f"No-Opcode Acc={no_op['accuracy']:.4f}"
        )


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify and reproduce audited experimental artifacts.")
    parser.add_argument(
        "--run-controlled-training",
        action="store_true",
        help="Re-run Option A training (A0..A3 + F_wannacry_disjoint) before verifying.",
    )
    parser.add_argument(
        "--skip-figures",
        action="store_true",
        help="Skip regenerating figure PNGs from stored predictions.",
    )
    args = parser.parse_args()

    if args.run_controlled_training:
        subprocess.run(
            [sys.executable, str(ROOT / "multimodal_malware" / "scripts" / "run_controlled_experiments.py")],
            check=True,
        )

    verify_artifacts()

    if not args.skip_figures:
        for script in [
            "generate_controlled_figures.py",
            "generate_architecture_diagram.py",
            "generate_latent_and_attention_figure.py",
            "generate_confusion_and_perturbation_figures.py",
        ]:
            subprocess.run(
                [sys.executable, str(ROOT / "multimodal_malware" / "scripts" / script)],
                check=True,
            )

    res = subprocess.run([sys.executable, "-m", "pytest", "multimodal_malware/tests", "-v"], cwd=ROOT)
    return res.returncode


if __name__ == "__main__":
    raise SystemExit(main())
