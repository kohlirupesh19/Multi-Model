# Repository Audit Report

**Repository:** `https://github.com/kohlirupesh19/Multi-Model.git`  
**Branch:** `main`  
**Latest Commit Hash:** `228183e` (`Merge pull request #2 from kohlirupesh19/publication-remediation`)  
**Audit Date:** 2026-11-25  

---

## 1. Environment & Hardware Inventory

- **Operating System:** macOS (Apple Silicon `arm64`)
- **Processor / RAM:** Apple M2, 16 GB Unified Memory
- **Python Version:** `3.14.7` (`/usr/local/bin/python3.14`)
- **PyTorch Version:** `2.14.0` (`mps` available: `True`, `cuda`: `False`)
- **Key Packages Verified:** `torch-geometric 2.8.0.post1`, `scikit-learn 1.9.1`, `capstone 5.0.9`, `lief 1.0.0`, `faiss-cpu 1.15.0`, `scipy 1.18.1`, `pandas 3.0.6`, `xgboost 3.4.1`, `pytest 9.1.1`, `python-docx 1.2.0`, `openpyxl 3.1.5`
- **Automated Test Suite (`pytest tests`):** **68 passed** in 9.99 s (note: `reproduce_all.py` and commit messages claim "71 tests", which does not match the 68 collected tests).

---

## 2. Dataset Provenance & Leakage Audit

1. **100K Catalog vs. 10K Materialized Cohort (`multimodal_malware/scripts/generate_benchmark_data.py`):**
   - `datasets/benchmark_100k/dataset_manifest.jsonl` (and `.json`) is a 100,000-record metadata catalog.
   - Only **10 shards** (`shard_000.pt`–`shard_009.pt`, 1,000 samples each = **10,000 materialized samples**) exist.
   - `train.py` caps active samples at `min(num_samples, 10000)`.
   - All 10,000 samples are **synthetically generated** using `random.Random(42 + i)` from 10 predefined statistical profiles (`5` benign subfamilies, `5` malware families) in `FAMILY_OPCODE_PROFILES`:
     - **Opcode sequences:** Tokenized mnemonics sampled from family-specific multinomial weights (`ops`, `ops_weights`), padded to length 1,024. Not disassembled from real binaries.
     - **CFGs:** Synthetic `BasicBlock` chains (`cfg_blocks` count, backward random branches at `cfg_branch_prob`), 16-D node features, not extracted from disassembled executables.
     - **System calls:** Random draws from family-specific API pools + `COMMON_RUNTIME_APIS`, dropped with probability 0.12 (`has_syscall=False`). Not collected from sandbox execution.
     - **Cross-modal pairing:** All three modalities share the same synthetic sample index `i` and profile dictionary `FAMILY_OPCODE_PROFILES[fam_name]` (statistically coupled via shared profile identity, **not** semantically paired from a common executable binary).

2. **Split Integrity (`datasets/train_split.pt.gz`, `val_split.pt`, `test_split.pt`, `seed_disjoint_test_split.pt`):**
   - `train_split.pt`: 7,000 samples (3,500 benign / 3,500 malware; `ransomware_wannacry`: 699).
   - `val_split.pt`: 1,500 samples (`ransomware_wannacry`: 144).
   - `test_split.pt`: 1,500 samples (756 benign / 744 malware; `ransomware_wannacry`: 157).
   - `seed_disjoint_test_split.pt`: 1,500 samples from indices `50000..51499` (disjoint RNG seeds `50042..51541`, same 10 `FAMILY_OPCODE_PROFILES`).
   - **SHA-256 hash overlap:** `train ∩ val = 0`, `train ∩ test = 0`, `train ∩ seed_disjoint = 0`.
   - **Temporal leakage & broken temporal split:** The generator assigns `timestamp = 1680000000 + (i % 365) * 86400`, creating 365 calendar days shared across train and val after `random.seed(42)` shuffling. Worse, **`test_split.pt` omits the `timestamp` key entirely**, so `evaluate.py --split temporal` falls back to `1680000000` for all 1,500 samples and slices the unordered list into four 375-sample chunks (`start_time == end_time == 1680000000` in `results/evaluation_temporal.json`).
   - **Family-holdout contamination:** `evaluation_family_holdout.json` evaluates `test_split.pt` and slices out the 157 `ransomware_wannacry` samples post hoc, despite **699 WannaCry samples in `train_split.pt` and 144 in `val_split.pt`**. This is **not** zero-day family generalization.

---

## 3. Model Checkpoint & Architecture Audit (`checkpoints/best_model.pt`)

- **File size:** `7,259,573` bytes (~6.92 MiB / 7.26 MB).
- **Exact Parameter Count (verified from `state_dict`):** **1,805,637** parameters (contradicting the 537,090 parameters hardcoded in `reproduce_all.py` and `reports/checkpoint_audit.csv`):
  - `opcode_encoder`: `1,380,224`
  - `cfg_encoder`: `135,171`
  - `syscall_encoder`: `256,640`
  - `fusion_layer`: `25,088`
  - `classifier`: `8,514`
- **Checkpoint Selection Epoch:** Saved at **Epoch 4** (val F1 = `0.999323`, val loss = `6.6290`), not Epoch 8 as claimed in `results/numerical_dictionary.csv`.
- **Actual Training Hyperparameters (`ckpt['config']`, from `scale_100k.yaml`):**
  - `batch_size = 64`, `epochs = 10`, `tau = 0.05`, `gamma = 0.5`, `lambda_sep = 0.1`, `label_smoothing = 0.05`, `modality_dropout = 0.15`, `grad_clip = 2.0`, `lr_encoder = 5e-4`, `lr_projection = 1e-3`, `lr_classifier = 2e-3` (though `trainer.py` line 220 overrides `lr_encoder` with `1e-5`, `lr_projection` with `1e-4`, `lr_classifier` with `5e-4` unless keys match). Note: `main.tex` Table 2 previously reported mismatched values (`batch_size = 32`, `grad_clip = 1.0`, `lr = 1e-4 / 3e-4`).

---

## 4. Mathematical & Code Parity Audit

1. **Opcode Transformer (`opcode_transformer.py`):**
   - Scales token embeddings by $\sqrt{d_e}$ (`* math.sqrt(self.embed_dim)`).
   - Uses **Pre-LN** (`norm_first=True`) plus a final `LayerNorm(embed_dim)` after the 2 encoder layers — contradicting `main.tex` Eqs. (6)–(7), which wrote Post-LN.
   - Uses a **2-layer MLP projection head** (`Linear(128->256) -> ReLU -> LayerNorm(256) -> Linear(256->128)`), not a single linear projection as written in `main.tex` Eq. (8).
   - **All-PAD NaN Hazard:** If `input_ids` are all `pad_idx=0` and `has_opcode_mask` is `True` (or omitted), `src_key_padding_mask` is all `True`, causing `MultiheadAttention` softmax over `-inf` to return **`NaN`**, collapsing predictions to class `0` (`acc=0.5040, F1=0.0000`). This explains the zero F1-score reported in the prior manuscript's Table 10 (Reviewer 3, Comment 3).
2. **CFG-GIN (`cfg_gin.py` & `pyg_compat.py`):**
   - Uses **directed** message passing (`src, dst = edge_index[0], edge_index[1]`; aggregates incoming messages from `src` into `dst`) with `LayerNorm(128) -> ReLU -> Dropout(0.1)` after each `GINConv`, and a 2-layer `MLP` projection head (`256 -> 128 -> 128`).
3. **Syscall BiLSTM (`syscall_bilstm.py`):**
   - `hidden_size=128` per direction (`256` concatenated), 2-layer MLP projection head (`256 -> 128 -> 128`), and `missing_embedding` of shape `[1, 128]` blended **after** projection (`avail * z_encoded + (1 - avail) * missing_embedding`), whereas `main.tex` stated $\mathbb{R}^{256}$ before projection.
4. **Volumetric GRAM (`gram.py`):**
   - Code computes:
     $$\mathcal{L}_{\text{GRAM}} = \frac{1}{N}\sum_{i=1}^{N} \det(G_i^+ + \epsilon I_3) - \lambda_{\text{sep}} \cdot \frac{1}{N}\sum_{i=1}^{N} \log\bigl(1 + \det(G_i^- + \epsilon I_3)\bigr)$$
     with `clamp(min=1e-7)` on determinants and $\epsilon = 10^{-4}, \lambda_{\text{sep}} = 0.1$.
   - The `main.tex` Fig. 3 caption falsely claimed a $-\log(\det(G)+\epsilon)$ barrier on positive determinants (not in `gram.py`), and `main.tex` Sec. 7.2 falsely claimed $\det(G^+) = 0$ implies collinearity (it implies linear dependence / rank $< 3$, which includes coplanar 2D subspaces).
5. **Batch-level Masking Bug (`multimodal_model.py` lines 115–124):**
   - `if has_opcode_mask is not None and not has_opcode_mask.all(): z_opcode = torch.zeros(...)` zeroes out the entire batch if even one sample lacks opcode.
   - If all three modalities are masked (`[0, 0, 0]`), `softmax([-1e9, -1e9, -1e9])` falls back to `[1/3, 1/3, 1/3]`.

---

## 5. Experimental Artifact & Unresolved Issues Audit

| Component / Artifact | Status | Findings |
| :--- | :--- | :--- |
| Primary Test Evaluation (`raw_eval_artifacts.npz`, `best_model.pt` on `test_split.pt`) | **Level 1 (Reproduced)** | `TP=740, TN=756, FP=0, FN=4`, `Acc=0.9973`, `F1=0.9973`, `ROC-AUC=1.0000`, `PR-AUC=1.0000`, `MCC=0.9947` on **synthetic** test split. |
| Training History (`training_history.json`) | **Level 2 (Stored Artifact)** | 10-epoch log (`7,616.4 s` total); `best_model.pt` saved at Epoch 4. |
| Simulated Robustness (`obfuscation_tester.py`, `robustness_results.json`) | **Level 4 (Simulated In-Memory Tensor Perturbation)** | Evaluates only `N=50` freshly generated synthetic samples (`FINAL_RESULTS.csv` scaled counts by 20x to `1,000`!). Does not touch real binaries or UPX. |
| Temporal (`evaluation_temporal.json`) & Family Holdout (`evaluation_family_holdout.json`) | **Invalid / Leakage** | Both reuse `test_split.pt` (`TP=740, TN=756, FP=0, FN=4`); WannaCry appears in train (699) & val (144); `test_split.pt` has no `timestamp` field. |
| Seed-Disjoint Split (`seed_disjoint_test_split.pt`) | **Level 1 (Reproducible Synthetic OOD Seed)** | `Acc=0.9933`, `Macro-F1=0.9933` (`TP=740, TN=750, FP=0, FN=10`), but uses the exact same 10 statistical generator profiles. |
| Hardcoded Ablations & Literature Baselines (`FINAL_RESULTS.csv`, `reproduce_all.py`, `mcnemar_statistical_tests.json`) | **Unverified / Hardcoded (Must Remove)** | `MalConv`, `Gemini`, `Asm2Vec`, `Concat MLP`, `w/o GRAM`, `w/o InfoNCE`, `w/o Opcode`, `w/o CFG`, `w/o Syscall` have NO training scripts or checkpoints in the repo; `mcnemar_statistical_tests.json` has identical `(c=2, d=2)` across all 12 rows; `generate_roc_curves.py` & `generate_pr_curves.py` generate analytical curves! |
| Missing-Modality Audit (`run_modality_ablation_audit.py` + our batched re-run) | **Level 1 (Reproduced)** | With proper masking: `M1 w/o Opcode = 0.9733`, `M2 w/o CFG = 0.9947`, `M3 w/o Syscall = 0.9947`, `M4 Syscall-only = 0.8447`, `M5 CFG-only = 0.8547`, `M6 Opcode-only = 0.9880`. Without masking + zeroed opcode: `NaN` collapse (`0.5040`, F1=`0.0000`). |
| Raw-Feature Tabular Baselines (`run_rf_mcnemar_audit.py` + our executed raw-feature suite) | **Level 1 (Reproduced)** | On raw TF-IDF (Opcode + Syscall) + 11 CFG features (`N=7,000 -> 1,500`): `AllRaw_RF` achieves `1.0000` (`p=0.125` vs Proposed), `AllRaw_MLP` achieves `0.9973` (`p=1.00`), `AllRaw_LinearSVM` `0.9827`, `AllRaw_LR` `0.9740`, `Summary11_RF` `0.9520`. |
| Similarity Index (`similarity/index.py`, `similarity_index.pt`) | **Partial / Leak-Fixed** | Uses PyTorch `torch.matmul` (NOT `faiss` `IndexFlatIP`, despite manuscript claims). Stored `similarity_index.pt` has 100 samples overlapping `test_split` by 12 samples. Our clean disjoint run (`7,000 train -> 1,500 test`): `P@1=1.0000`, `P@5=0.9993`, `P@10=0.9989` (synthetic behavioral profiles). |
| Sandbox Integrations (`cuckoo.py`, `local_vm.py`) | **Stub / Mock** | `CuckooBackend.analyze` returns `UNAVAILABLE`; `LocalVMBackend.analyze` returns a hardcoded 4-syscall list. |


---

---

---

## 6. Post-Audit Controlled Experiments Executed (Option A Suite)

All controlled experiments were executed against `Multi-Model` commit `228183e` on Apple M2 (`arm64`, macOS, Python `3.14.7`, PyTorch `2.14.0`, `mps` + CPU) with saved per-sample `.npz` prediction arrays:

1. **Controlled 4-Arm Loss Ablation (`N=7,000` train, `N=1,500` val, `N=1,500` test, `seed=42`, `6 epochs`):**
   - `A0 (Cls only)`: Full Acc `0.9967`, Masked No-Opcode `0.8460`, mean $\det(G^+)=0.7733`.
   - `A1 (Cls+InfoNCE)`: Full Acc `0.9993`, Masked No-Opcode `0.9680`, mean $\det(G^+)=0.3936$.
   - `A2 (Cls+GRAM, no InfoNCE)`: Full Acc `0.9973`, Masked No-Opcode `0.8687`, mean $\det(G^+)=0.0031` (converges to anti-aligned cosines $\rho_{og}=-0.954, \rho_{os}=-0.965, \rho_{gs}=0.959$).
   - `A3 (Cls+InfoNCE+GRAM)`: Full Acc `0.9987`, Masked No-Opcode **`0.9753`**, mean $\det(G^+)=0.0591$ (positive cosines `0.886, 0.842, 0.716`), Seed-Disjoint `0.9993`, Disjoint Retrieval `P@1 = 0.9993`.
2. **Strictly WannaCry-Excluded Generalization (`F_wannacry_disjoint`, `train=6,301`, `val=1,356`, zero WannaCry):**
   - Known families + Benign (`N=1,343`): Acc `0.9985` (`TP=587, TN=754, FP=2, FN=0`).
   - Unseen `ransomware_wannacry` (`N=157`): Recall **`0.0000`** (`0/157`, mean `p_malware = 0.0208`), proving prior `100.0%` WannaCry holdout was caused by training/validation leakage.
3. **Full `N=1,500` In-Memory Tensor Perturbations & Idle Apple M2 CPU Profiling:**
   - `A3` under simulated packing masking (`0.9773` vs. `best_model.pt` `0.9027`), unmasked dead-code token noise (`0.6693` vs. `0.5520`), CFG Gaussian noise (`0.9987`), syscall drop (`0.9973`).
   - Idle Apple M2 CPU single-sample forward pass (`n=50`): `mean = 23.78 ms`, `p50 = 23.76 ms`, `p95 = 25.37 ms`; single-query PyTorch `7K x 128` cosine search (`n=200`): `mean = 0.74 ms`.
