# Experimental Reproduction Instructions

All revised results reported in `Manuscript_Revised_Clean.docx` derive from `Multi-Model` (`commit 228183e`, branch `main`) on Apple Silicon M2 (16 GB Unified Memory, macOS `arm64`, Python `3.14.7`, PyTorch `2.14.0`, `torch-geometric 2.8.0.post1`, `scikit-learn 1.9.1`).

## 1. Automated Code Verification
```bash
cd Multi-Model
/usr/local/bin/python3.14 -m pytest tests -q
# Expected: 68 passed in ~10s (note: reproduce_all.py documents 71, actual collected count is 68)
```

## 2. Controlled 4-Arm Loss Ablation & Strict WannaCry-Excluded Run (MPS)
```bash
/usr/local/bin/python3.14 -u /Users/rupesh/.gemini/antigravity/brain/e445c90e-d0b3-4b3d-b8e5-07a1987da8fe/scratch/run_controlled_experiments.py
```
Generates checkpoints, per-sample `.npz` prediction vectors, and metric JSONs under `/Users/rupesh/Documents/manuscript_source/controlled_experiments/`:
- `A0_cls_only_*` (Acc full `0.9967`, masked no-opcode `0.8460`)
- `A1_cls_infonce_*` (Acc full `0.9993`, masked no-opcode `0.9680`)
- `A2_cls_gram_*` (Acc full `0.9973`, masked no-opcode `0.8687`, anti-aligned `det(G+)=0.0031`)
- `A3_cls_infonce_gram_*` (Acc full `0.9987`, masked no-opcode `0.9753`, `det(G+)=0.0591`)
- `F_wannacry_disjoint_*` (Trained on `6,301` non-WannaCry samples; `0/157` unseen WannaCry recalled, mean `p_malware = 0.0208`)

## 3. Statistics, Paired McNemar Tests, and Figures
```bash
/usr/local/bin/python3.14 /Users/rupesh/.gemini/antigravity/brain/e445c90e-d0b3-4b3d-b8e5-07a1987da8fe/scratch/run_stats_and_figs.py
/usr/local/bin/python3.14 /Users/rupesh/.gemini/antigravity/brain/e445c90e-d0b3-4b3d-b8e5-07a1987da8fe/scratch/make_fig5_fig6.py
```
Outputs verified CIs & Holm-Bonferroni McNemar outputs in `controlled_experiments/verified_statistical_tests.json` and 300-DPI PNG figures under `figures_revised/`.

> **Note on XGBoost (arm64 Python 3.14):** `xgboost 3.4.1` segfaults (`exit 139`) on this runtime (`macOS arm64 + Python 3.14`); gradient-boosted tabular trees are instead benchmarked cleanly via `scikit-learn`'s `HistGradientBoostingClassifier` (`AllRaw_HGB`).
