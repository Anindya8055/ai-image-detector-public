# Training a custom detector (Google Colab)

This machine has **no CUDA GPU** (Intel UHD integrated graphics, CPU-only PyTorch build), so
training here is not practical. Use Google Colab's free T4 GPU instead, then copy the trained
weights back into `backend/weights/` and point the app at them.

## Why this improves accuracy

The stock ensemble uses general-purpose public models. Fine-tuning **SwinV2-Small on the
OpenFake dataset** is the highest-value upgrade available:

| | Model | Reported result |
|---|---|---|
| Baseline (GenImage-trained) | — | F1 0.88 |
| **SwinV2-Small on OpenFake** | ~50M params | **F1 0.99** |

OpenFake ([`ComplexDataLab/OpenFake`](https://huggingface.co/datasets/ComplexDataLab/OpenFake))
is 2.46M images, CC-BY-SA-4.0, ungated, and — critically — its **test split holds out
generators that never appear in training**, so the reported score reflects generalization to
unseen generators rather than memorization. SwinV2-Small at ~50M params also runs acceptably
on this CPU-only machine at inference time, unlike heavier 700M+ ensembles.

## Steps

1. Open [colab.research.google.com](https://colab.research.google.com) → **Upload notebook** →
   select `training/train_openfake_colab.ipynb` from this repo.
2. **Runtime → Change runtime type → T4 GPU** (free tier is enough).
3. Run all cells. The notebook streams a subset of OpenFake (no 3.44TB download), fine-tunes
   SwinV2-Small, evaluates on a held-out split, and saves the model.
4. Download the produced `openfake-swinv2.zip` from the notebook's final cell.
5. Unzip it into `backend/weights/` so you have:
   `backend/weights/openfake-swinv2/` (containing `config.json`, `model.safetensors`, etc.)
6. Set this in `backend/.env`:
   ```
   HF_MODEL_NAME_CUSTOM=openfake-swinv2
   ```
7. Restart the backend. Check `GET /health` — `openfake-swinv2` should appear in `active_models`,
   and it will carry the highest ensemble weight (0.55).

## Tuning the run

In the notebook's config cell:

- `TRAIN_SAMPLES` / `EVAL_SAMPLES` — start at 20k/2k (about 30-50 min on a T4). Raise for
  better accuracy if you have Colab time; the dataset supports far more.
- `EPOCHS` — 2 is usually enough when starting from pretrained ImageNet weights.
- `MODEL_ID` — `microsoft/swinv2-small-patch4-window8-256` by default. Swap for
  `microsoft/swinv2-base-patch4-window8-256` if you want more capacity and can accept slower
  CPU inference locally.

## Honest expectations

- The F1 0.99 figure is the *paper's* result on OpenFake's own test split. Your fine-tune on a
  20k subset will land lower — measure it, don't assume it. The notebook prints a real
  confusion matrix and per-class precision/recall so you see the actual number.
- Accuracy on **your** images is what matters. After training, run
  `python -m training.benchmark` (see below) against your own labeled folders.

## Measuring real accuracy locally

Once you have labeled images, put them in:

```
test_images/real/          # photos you know are real
test_images/ai_generated/  # images you know are AI-generated
```

Then run, with the backend up:

```bash
python -m training.benchmark --api http://127.0.0.1:8002
```

It reports accuracy, precision, recall, F1, and a confusion matrix over the whole ensemble —
the honest, end-to-end number for your own data.
