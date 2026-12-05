# Model Checkpoints

This directory contains the reference trained PyTorch checkpoints and logs for the Tri-Modal Malware Detection network (`1,805,637` trainable parameters).

## Files

- `best_model.pt` (~7.26 MB) — Reference best checkpoint saved at Epoch 4 (`0.9973` accuracy / `0.9973` F1 / `1.0000` ROC-AUC on `datasets/test_split.pt`, `N = 1,500`).
- `latest_model.pt` (~7.26 MB) — Final state checkpoint at Epoch 10 (`val_loss = 6.1110` noted in `model_manifest.json`).
- `model_manifest.json` — Serialized checkpoint metadata recorded after Epoch 10 (`latent_dim = 128`, `tau = 0.05`, `gamma = 0.5`).
- `training_history.json` — Epoch-by-epoch training logs across the 10-epoch reference run.
