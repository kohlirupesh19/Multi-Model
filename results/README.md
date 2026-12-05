# Experimental Results & Verified Artifacts

This directory contains **only independently verified, prediction-backed experimental artifacts**. Legacy analytical ROC/PR files, unexecuted ablation stubs, reused-split temporal evaluations, and leaked family holdout JSONs were removed during the post-review scientific audit.

## Contents

- `evaluation_test.json` — Clean nominal evaluation of `checkpoints/best_model.pt` (Epoch 4, `1,805,637` parameters) on `datasets/test_split.pt` (`N = 1,500`): Acc `0.9973`, Prec `1.0000`, Rec `0.9946`, F1 `0.9973`, ROC-AUC `1.0000` (`TP=740, TN=756, FP=0, FN=4`).
- `raw_eval_artifacts.npz` — Raw test-set predictions, probabilities, attention weights (`alphas`), 128-D fused embeddings (`z_fused`), and family labels for `best_model.pt`.
- `independent_verification_results.json` — Independent audit check confirming `best_model.pt` checkpoint parity on `test_split.pt` and `seed_disjoint_test_split.pt`.
- `controlled_experiments/` — Complete Option A suite (trained and evaluated on identical splits, `seed = 42`, `epochs = 6`, `batch_size = 64`):
  - `A0_cls_only_*` (`0.9967` full acc / `0.8460` no-opcode acc)
  - `A1_cls_infonce_*` (`0.9993` full acc / `0.9680` no-opcode acc)
  - `A2_cls_gram_*` (`0.9973` full acc / `0.8687` no-opcode acc)
  - `A3_cls_infonce_gram_*` (`0.9987` full acc / `0.9753` no-opcode acc)
  - `F_wannacry_disjoint_*` (`6,301` disjoint train samples; `0.8940` acc, `0 / 157` WannaCry recall)
  - `classical_and_unimodal_cpu.json` & `classical_*_preds.npz` / `unimodal_*_preds.npz` — CPU baselines (LR, LinearSVM, RF, HGB, MLP) and unimodal neural baselines under full and missing-modality protocols.
  - `n1500_perturbation_verified.json` — Same-split (`N = 1,500`) synthetic perturbation evaluation for `best_model.pt` and `A3`.
  - `cpu_latency_verified.json` — CPU single-sample forward inference (`23.78 ± 1.11 ms`, `n=50`) and 7,000-sample index retrieval (`0.7433 ms`, `n=200`).
  - `verified_statistical_tests.json` — Wilson & 10,000-resample bootstrap 95% CIs plus exact two-sided McNemar comparisons.
