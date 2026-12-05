# Tri-Modal Malware Representation Learning & Audited Controlled Benchmark

[![Python 3.9–3.14](https://img.shields.io/badge/python-3.9--3.14-blue.svg)](https://www.python.org/downloads/)
[![PyTorch 2.2+](https://img.shields.io/badge/PyTorch-2.2+-ee4c2c.svg)](https://pytorch.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](./LICENSE)

This repository contains the **scientifically audited codebase, synthetic benchmark artifacts, controlled experiments, revised figures, and publication deliverables** for multimodal malware representation learning over three paired synthetic modalities:

1. **Static Opcode Sequences** encoded with a 2-layer Transformer (`OpcodeTransformer`, 4 attention heads, `d_model = 128`, sequence length 1,024, vocabulary size 256).
2. **Control-Flow Graphs (CFG)** encoded with a 3-layer Graph Isomorphism Network (`CFGGINEncoder`, 16-D node features, hidden dim 128).
3. **Dynamic System-Call Traces** encoded with a 2-layer Bidirectional LSTM (`SyscallBiLSTMEncoder`, vocabulary size 512, sequence length 512, 12% random availability dropout during dataset generation).

Modalities are projected onto L2-normalized 128-D hyperspherical embeddings (`1,805,637` trainable parameters total) aligned via **symmetric InfoNCE** (`tau = 0.05`) and **Gramian Representation Alignment Measure (GRAM)** volume minimization (`gamma = 0.5`), and fused via an **availability-aware attention gate** (`AttentionFusion`).

---

## Scope & Scientific Integrity Notice

> **Important Provenance Clarification:** All materialized samples in `datasets/` (`10,000` labeled samples across 7,000 train / 1,500 val / 1,500 test, plus a `100,000`-entry JSONL catalog and a `seed_disjoint_test_split.pt`) are **programmatically synthesized** from 10 predefined statistical family profiles (`Random(42 + i)`). They are **not** extracted from real executable binaries. Accordingly, no claims of real-world or chronological zero-day detection are made; all experiments establish controlled algorithmic behavior on synthetic multimodal data and expose real failure modes under distribution shift and feature masking.

During the post-review repository audit, all previously invalid, analytical, or leakage-affected files (analytical ROC/PR scripts, unexecuted/hardcoded ablation tables, reused-split temporal JSONs, leaked WannaCry holdout files, and the 100-item `similarity_index.pt`) were removed. Only independently verified, prediction-backed experiments are retained.

---

## Key Verified Results (`N = 1,500` Test Split)

| Configuration / Experiment | Acc | F1 (Bin) | ROC-AUC | FP / FN | No-Opcode Acc | Evidence Artifact |
|---|---:|---:|---:|---:|---:|---|
| **Reference `best_model.pt` (Ep 4)** | **0.9973** | **0.9973** | **1.0000** | 0 / 4 | — | `results/evaluation_test.json` |
| **`A0` Cls Only (6 ep, seed 42)** | 0.9967 | 0.9966 | 0.9999 | 4 / 1 | 0.8460 | `results/controlled_experiments/A0_cls_only_results.json` |
| **`A1` Cls + InfoNCE (6 ep)** | 0.9993 | 0.9993 | 1.0000 | 1 / 0 | 0.9680 | `results/controlled_experiments/A1_cls_infonce_results.json` |
| **`A2` Cls + GRAM (6 ep)** | 0.9973 | 0.9973 | 1.0000 | 4 / 0 | 0.8687 | `results/controlled_experiments/A2_cls_gram_results.json` |
| **`A3` Cls + InfoNCE + GRAM (6 ep)** | **0.9987** | **0.9987** | **1.0000** | 2 / 0 | **0.9753** | `results/controlled_experiments/A3_cls_infonce_gram_results.json` |
| **`F` Strict WannaCry-Excluded (`6,301` tr)** | 0.8940 | 0.8807 | 0.9247 | 2 / 157 | 0.8700 | `results/controlled_experiments/F_wannacry_disjoint_results.json` |

### Critical Empirical Findings
- **Missing-Modality Robustness (`A3` vs. `A0` / `A2`):** Removing static opcodes at test time causes `A0` (cross-entropy only) to drop to `0.8460` accuracy (`McNemar p = 1.05e-35`) and `A2` (GRAM without InfoNCE) to `0.8687`, whereas **`A3` (InfoNCE + GRAM)** retains **`0.9753` accuracy** (`0.9748` F1), demonstrating genuine cross-modal transfer.
- **Unseen-Family Negative Result (`F_wannacry_disjoint`):** After purging all `ransomware_wannacry` samples from training (`6,301` remaining) and validation (`1,356`), the classifier achieves `0.9993` validation accuracy on known families yet records **`0 / 157` recall (FN = 157)** on unseen WannaCry test samples (`0.9247` ROC-AUC), directly refuting prior leaked zero-day claims.
- **Same-Split Perturbation Audit (`N = 1,500`):** Simulated synthetic tensor perturbations drop `best_model.pt` accuracy from `0.9973` to `0.9027` under packed-like profile perturbation and **`0.5520`** (`0.1765` F1) under high-volume NOP/dead-code injection, highlighting static-opcode dominance.

---

## Code Fixes Applied During Audit

1. **`OpcodeTransformer` All-PAD `NaN` Guard** ([`multimodal_malware/models/opcode_transformer.py`](./multimodal_malware/models/opcode_transformer.py)): Unmasks position 0 inside self-attention (`attn_mask`) when a row contains all `PAD` tokens while keeping pooled outputs zeroed via the unmutated pooling mask.
2. **Per-Sample Modality Masking** ([`multimodal_malware/models/multimodal_model.py`](./multimodal_malware/models/multimodal_model.py)): Replaced batch-wide zero collapse (`not mask.all()`) with element-wise per-sample masking (`* mask.view(B, 1).float()`), enabling mixed-availability batches.
3. **Cached Retrieval Index Matrix** ([`multimodal_malware/similarity/index.py`](./multimodal_malware/similarity/index.py)): Cached the L2-normalized index tensor (`self._cached_matrix`), achieving `0.7433 ms` mean Top-10 CPU search latency over 7,000 vectors.

---

## Repository Layout

```
Multi-Model/
├── CHANGELOG.md                          # Detailed audit & revision changelog
├── README.md                             # This file
├── reproduce_all.py                      # End-to-end verification & figure regeneration CLI
├── checkpoints/                          # Reference checkpoint (best_model.pt, Ep 4, 1,805,637 params)
├── configs/                              # YAML hyperparameters & training/eval configs
├── datasets/                             # 10K synthetic splits (train_split.pt.gz, val, test, seed_disjoint, 100K catalog)
├── docs/                                 # Repository_Audit_Report.md, Traceability Matrix (.xlsx), Evidence Ledger (.csv)
├── figures/                              # 7 publication-ready 300-DPI figures derived strictly from stored artifacts
├── manuscript/                           # Revised Word/PDF manuscript, Marked revision, Response to Reviewers, BibTeX
├── multimodal_malware/                   # Core Python package, scripts/, and audited pytest suite (tests/)
└── results/
    ├── evaluation_test.json              # Reference best_model.pt metrics on N=1,500 test_split.pt
    ├── raw_eval_artifacts.npz            # Stored reference predictions, probabilities, alphas, z_fused
    ├── independent_verification_results.json
    └── controlled_experiments/           # Verified Option A arms (A0..A3, F_wannacry_disjoint), McNemar, CIs, perturbations
```

---

## Quick Verification & Reproduction

```bash
# 1. Verify environment, run full audited pytest suite, and validate all artifact metrics:
python reproduce_all.py

# 2. Regenerate all empirical plots & statistical tests from stored predictions:
python multimodal_malware/scripts/generate_controlled_figures.py
python multimodal_malware/scripts/generate_latent_and_attention_figure.py
python multimodal_malware/scripts/generate_confusion_and_perturbation_figures.py
python multimodal_malware/scripts/generate_architecture_diagram.py

# 3. (Optional, ~1.5-2h on CPU/MPS) Re-train A0..A3 & F_wannacry_disjoint from scratch:
python reproduce_all.py --run-controlled-training
```
