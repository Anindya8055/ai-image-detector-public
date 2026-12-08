# AI Image Detector

![AI Image Detector](docs/cover.jpg)


A fully local, production-ready web application that determines whether an uploaded image
is **AI Generated**, **Human/Real Photograph**, **AI Edited**, or **Unknown** (low confidence),
with probability scores, a confidence score, model used, processing time, and human-readable
explanations.

Everything runs locally: FastAPI + PyTorch/transformers backend, React + TypeScript frontend,
SQLite storage. No cloud services required. If a HuggingFace model cannot be downloaded
(no internet), the app automatically falls back to a heuristic-only detection mode — it never crashes.

## Architecture

```
                         ┌─────────────────────────┐
                         │        Browser           │
                         │  React + TS + Tailwind   │
                         │  Chart.js visualizations │
                         └───────────┬──────────────┘
                                     │ HTTP (fetch)
                                     ▼
                         ┌─────────────────────────┐
                         │     FastAPI backend      │
                         │  /detect  /batch-detect  │
                         │  /history /health        │
                         └───────────┬──────────────┘
                                     │
             ┌───────────────────────┼───────────────────────┐
             ▼                       ▼                        ▼
   ┌───────────────────┐  ┌────────────────────┐   ┌─────────────────────┐
   │ image_validation   │  │ DetectorManager     │   │ SQLite (SQLAlchemy) │
   │ metadata_extraction│  │  ├─ HFDetector       │   │ DetectionResult     │
   │ thumbnail (EXIF-   │  │  │  (transformers    │   │ BatchJob            │
   │  stripped)          │  │  │   pipeline, lazy) │   └─────────────────────┘
   │ explanation_service │  │  └─ HeuristicDetector│
   └───────────────────┘  │     (FFT/noise/color/│
                            │      compression,    │
                            │      always works)    │
                            └────────────────────┘
```

## Folder structure

```
backend/
  api/            FastAPI routers: detect.py, batch.py, history.py, health.py
  core/           config.py (.env settings), logging.py, rate_limit.py
  database/       db.py, models.py, init_db.py (SQLAlchemy + SQLite)
  schemas/        Pydantic request/response models
  services/       validation, preprocessing, metadata, explanation, history, pipeline orchestration
  detectors/      detector_base.py (interface), detector_manager.py (ensemble), models/ (HF + heuristic)
  utils/          file_utils.py, thumbnail.py
  weights/        local HF model cache (gitignored)
  tests/          pytest unit + API tests
  main.py         FastAPI app factory
frontend/
  src/components/ UploadZone, ResultCard, ConfidenceMeter, ProbabilityChart, ConfidenceGauge,
                   MetadataPanel, ExplanationList, HistoryTable, BatchUploadPanel
  src/pages/      HomePage, HistoryPage
  src/hooks/      useDetectImage, useHistory
  src/services/   api.ts
  src/types/      TypeScript types mirroring backend schemas
training/
  train_openfake_colab.ipynb  Colab notebook: fine-tune SwinV2 on OpenFake (free T4 GPU)
  benchmark.py                Measure real accuracy against your own labeled images
  README.md                   Training + evaluation guide
start.ps1         Windows one-command startup
start.sh          macOS/Linux one-command startup
```

## Installation (Windows 11 + PowerShell)

Prerequisites: Python 3.11+ (3.13 tested), Node.js 18+, npm.

```powershell
git clone <this-repo>  # or just use the existing folder
cd "AI image Detector"
./start.ps1
```

`start.ps1` will:
1. Create a `venv/` virtual environment if missing.
2. Install backend dependencies from `backend/requirements.txt`.
3. Initialize the SQLite database (`backend/database/detector.db`).
4. Install frontend dependencies (`npm install`) if `node_modules` is missing.
5. Launch `uvicorn` (http://127.0.0.1:8000) and `vite dev` (http://127.0.0.1:5173) concurrently.

Open **http://127.0.0.1:5173** in your browser.

To run manually instead:

```powershell
# Backend
cd backend
python -m venv ../venv
../venv/Scripts/pip install -r requirements.txt
$env:PYTHONPATH = ".."
../venv/Scripts/python -m backend.database.init_db
../venv/Scripts/uvicorn backend.main:app --reload

# Frontend (separate terminal)
cd frontend
npm install
npm run dev
```

Copy `backend/.env.example` to `backend/.env` and adjust as needed (already done by default).

## How the detection pipeline works

1. **Validation** (`services/image_validation.py`) — checks extension, size (≤20MB), and
   actually decodes the file with Pillow to reject disguised non-images.
2. **Metadata extraction** (`services/metadata_extraction.py`) — reads EXIF (camera make/model,
   software tag), estimates JPEG compression quality, computes Shannon entropy. This happens
   **before** any EXIF stripping.
3. **Thumbnail generation** (`utils/thumbnail.py`) — creates an EXIF-stripped JPEG thumbnail
   for safe display/serving.
4. **Detection** (`detectors/detector_manager.py`) — runs a dynamic registry of detectors,
   each with a `(base_weight)` and two gates: `is_available()` (did the detector load
   successfully?) and `applies(image)` (is this detector relevant to *this* image?). Only
   detectors that pass both gates contribute to the final result:
   - `HFDetector` (**custom**, weight 0.55) — *optional*, only active when
     `HF_MODEL_NAME_CUSTOM` is set. This is your own fine-tuned checkpoint (see
     [training/README.md](training/README.md)); it carries the highest weight because it is
     tuned to the distribution you actually care about.
   - `HFDetector` (primary, weight 0.40) — `Ateeqq/ai-vs-human-image-detector`, a SigLIP-based
     classifier fine-tuned on 120k AI/human images (~99.2% reported test accuracy).
   - `HFDetector` (secondary, weight 0.25) — `Organika/sdxl-detector`, a diffusion/SDXL
     specialist. Two differently-trained models catch different generator families and
     disagree usefully — both sets of reasoning are surfaced in the explanation.
   - `HeuristicDetector` (weight 0.20) — always available offline, zero downloads. Combines
     FFT frequency-artifact analysis, noise-pattern analysis, color-statistics analysis, and
     JPEG block-grid compression analysis into a probability score.
   - `FaceConsistencyDetector` (weight 0.15) — only *applies* when OpenCV's bundled Haar
     cascades detect a face in the image; skipped entirely otherwise. Checks facial symmetry
     (AI faces are often unnaturally symmetric) and eye-pair plausibility (missing/extra/odd
     eye regions — the classic "AI can't do eyes" tell).
   - `GraphicDetector` (weight 0.55) — only *applies* to **non-photographic** images (logos,
     posters, icons, screenshots). See "Photographs vs graphics" below.
   - All `HFDetector` instances lazily load on first use so a missing/slow model never blocks
     app startup; if a model fails to load (no internet, not cached), `is_available()` returns
     `False` and it's excluded from the ensemble.
   - **Combination**: confidence-weighted voting. Each contributing detector's influence is
     `base_weight × its own reported confidence`, normalized across whichever detectors
     actually contributed for this image (so if a detector opts out, the rest re-normalize
     rather than leaving weight on the table). Overall confidence blends mean per-detector
     confidence with how much the detectors *agree* with each other. `model_used` lists every
     detector that actually contributed.

   ### Photographs vs graphics

   Photo-trained detectors reason like *"no camera sensor noise ⇒ probably AI"*, which is
   simply invalid for a hand-drawn vector logo — that logic once made the app call the
   Coca-Cola logo "AI generated". So `services/image_type.py` first classifies each image as
   **photograph / illustration / graphic** using color diversity, flat-region fraction, edge
   crispness, and entropy. For non-photographic images the photo-oriented detectors are
   down-weighted (to 10% for flat graphics, 35% for illustrations) and `GraphicDetector` leads.

   `GraphicDetector` keys primarily on **color quantization**: a human-designed logo reuses a
   small palette of exact RGB values (typically a few hundred colors covering ~90%+ of the
   image), whereas a generative model emits thousands of near-duplicate colors. Edge sharpness
   is only a *minor corroborating* signal — real logos ship as anti-aliased PNG exports, so
   their edges are smooth, and judging them on edge hardness misreads genuine vector art as AI.

   **Gradient logos** (Instagram, Ferrari, Chevrolet, …) are handled by a specific correction:
   a smooth gradient legitimately produces thousands of colors, so color count alone would
   condemn it. But a vector gradient is pure mathematical interpolation and is therefore
   essentially *noiseless away from edges*, while generative output carries micro-texture. So a
   high color count only counts as evidence of AI when the image also has that texture
   (`smoothness_residual`). Measured on 108 real logos, this moved the detector from 96 to 103
   correctly reading as human-made.
   - If no HF model is available, the heuristic (and, when applicable, face) detectors still
     run and the response explicitly notes it in the explanation.
5. **Explanation** (`services/explanation_service.py`) — merges detector reasoning with
   metadata-derived signals (missing EXIF, camera info present, entropy) into a human-readable
   list.
6. **Verdict** — `AI Generated` (prob ≥ 0.6), `Human` (prob ≤ 0.4), `AI Edited` (ambiguous
   probability + editing-software EXIF tag detected), or `Unknown` (low overall confidence or
   ambiguous probability with no editing signal).
7. **Persistence** — result saved to SQLite via SQLAlchemy (`DetectionResult` table).

### Adding a new detector model

1. Create `backend/detectors/models/my_detector.py` implementing `BaseDetector`
   (`name`, `is_available()`, `predict(image) -> DetectorPrediction`, and optionally override
   `applies(image) -> bool` if the detector should only run for certain images, e.g. a
   hands-consistency or text-artifact detector).
2. Add `(MyDetector(), base_weight)` to the `_registry` list in `DetectorManager.__init__`
   (`backend/detectors/detector_manager.py`).
3. No other code changes required — `DetectorManager.run()` iterates the registry, calls
   `is_available()` / `applies()` to decide whether to include it, and folds its prediction
   into the confidence-weighted ensemble automatically. Schemas and API already accept the
   resulting probability, confidence, and reasons.

## API documentation

### `POST /detect`
Multipart upload, single image field `file`.

```bash
curl -X POST http://127.0.0.1:8000/detect -F "file=@photo.jpg"
```

Response:
```json
{
  "id": "a1b2c3...",
  "ai_probability": 0.82,
  "human_probability": 0.18,
  "confidence": 0.74,
  "verdict": "AI Generated",
  "model_used": "Organika/sdxl-detector+heuristic",
  "processing_time_ms": 145.2,
  "explanation": ["...", "..."],
  "metadata": { "width": 1024, "height": 1024, "format": "PNG", "...": "..." },
  "thumbnail_url": "/thumbnails/abcd1234_thumb.jpg",
  "original_filename": "photo.jpg",
  "created_at": "2026-07-28T12:00:00"
}
```

### `POST /batch-detect`
Multipart upload, multiple files under field `files`. Returns `{ batch_id, total_images, results: DetectionResponse[] }`.

### `GET /history?page=1&page_size=20`
Paginated past detections: `{ total, page, page_size, items: HistoryItem[] }`.

### `DELETE /history/{id}`
Deletes a detection record and its stored file/thumbnail. Returns `{ deleted: true, id }` or 404.

### `GET /health`
```json
{ "status": "ok", "hf_model_loaded": false, "hf_model_name": null, "mode": "heuristic-only", "database_ok": true }
```

## Validation & security

- Allowed formats: jpg, jpeg, png, webp, tiff. Max size 20MB (configurable via `.env`).
- Filenames sanitized; stored files renamed to random UUIDs.
- Content verified with Pillow (`Image.verify()` + full decode), not just by extension.
- Basic in-memory sliding-window rate limiting on `/detect` and `/batch-detect`
  (`backend/core/rate_limit.py`, configurable via `RATE_LIMIT_PER_MINUTE`).
- Uploaded files are never executed. Thumbnails always strip EXIF before being served;
  EXIF is extracted for the metadata report before stripping.

## Configuration (`backend/.env`)

See `backend/.env.example` for all variables: `UPLOAD_DIR`, `THUMBNAIL_DIR`, `DATABASE_URL`,
`MAX_UPLOAD_SIZE_MB`, `ALLOWED_EXTENSIONS`, `MODEL_CACHE_DIR`, `CORS_ORIGINS`, `HF_MODEL_NAME`,
`HF_MODEL_NAME_SECONDARY`, `HF_MODEL_NAME_CUSTOM`, `FACE_CONSISTENCY_ENABLED`, `RATE_LIMIT_PER_MINUTE`.

To switch to PostgreSQL later, only `DATABASE_URL` needs to change (e.g.
`postgresql+psycopg2://user:pass@host/db`) — all queries go through SQLAlchemy ORM.

## Running tests

```powershell
$env:PYTHONPATH = "."
./venv/Scripts/python -m pytest backend/tests -v
```

## Improving accuracy (training your own model)

The stock ensemble uses general-purpose public models. To go further, fine-tune your own
detector on the [OpenFake](https://huggingface.co/datasets/ComplexDataLab/OpenFake) dataset
(2.46M images, CC-BY-SA-4.0, ungated) and plug the result in as the highest-weighted detector.

Training needs a CUDA GPU, so it runs in **Google Colab** (free T4) rather than locally —
see **[training/README.md](training/README.md)** for the full walkthrough. In short:

1. Upload `training/train_openfake_colab.ipynb` to Colab, select a T4 GPU, run all cells.
2. Unzip the produced weights into `backend/weights/openfake-swinv2/`.
3. Set `HF_MODEL_NAME_CUSTOM=openfake-swinv2` in `backend/.env` and restart.

### Measuring real accuracy

Don't trust published benchmark numbers for *your* images — measure. Fetch a labeled
ground-truth set (streams a small sample; no full download):

```bash
python -m training.fetch_test_set --per-class 20
```

Then, with the backend running:

```bash
python -m training.benchmark --api http://127.0.0.1:8002
```

It reports accuracy, precision, recall, F1, and a confusion matrix for the full ensemble,
and lists exactly which files were false positives/negatives. You can also drop your own
images into `test_images/real/` and `test_images/ai_generated/` instead.

#### Measured baseline

On 40 images from OpenFake's **held-out test split** (generators unseen during that dataset's
training), stock ensemble, no custom fine-tune:

| Metric | Value |
|---|---|
| Accuracy | **87.1%** (31 decisive) |
| Precision | 82.4% |
| Recall | **93.3%** |
| F1 | 0.875 |
| Abstained (`Unknown`) | 9 of 40 |

Read this as: the ensemble **catches AI reliably** (93% recall) but **over-flags real photos**
(3 false positives → 82% precision), and it abstains on ~22% of images rather than guessing.
Fine-tuning on OpenFake (see above) is the main lever for improving both numbers.

Separately, on 30 real brand logos (a graphics-only, one-sided false-positive check):
**29/30 correctly read as human-made**.

## Deployment notes

- For production, run `uvicorn backend.main:app` behind a reverse proxy (nginx/Caddy) with
  TLS termination, and serve the frontend's `npm run build` output as static files (or via
  the same reverse proxy).
- Pin `CORS_ORIGINS` to the real frontend origin.
- Consider moving `/batch-detect` to a background task queue (Celery/RQ/arq) for large batches
  — the service layer (`services/detection_pipeline.py`) already isolates per-image processing
  so this is a drop-in change.
- Mount `backend/weights`, `backend/uploads`, `backend/thumbnails`, and the SQLite file as
  persistent volumes if containerized.

## Future ready

The architecture is intentionally extension-friendly:

- **Video detection**: add `backend/detectors/models/video_detector.py` sampling frames with
  OpenCV and reusing `DetectorManager`; add a `POST /detect-video` router mirroring `detect.py`.
- **Deepfake detection**: add a specialized face-region detector under `detectors/models/`
  registered alongside the existing detectors; no changes needed to the API contract.
- **Watermark detection**: add a `services/watermark_service.py` and surface results as an
  additional field in `DetectionResponse` (`schemas/detection.py`).
- **Auth**: add a `backend/core/auth.py` with FastAPI `Depends`-based JWT/session auth and
  wrap routers with `Depends(get_current_user)`; add a `users` table via SQLAlchemy.
- **Docker**: add `Dockerfile`s for `backend/` and `frontend/` plus a `docker-compose.yml`
  wiring in a Postgres service (just change `DATABASE_URL`).
- **Kubernetes**: containerize as above, then add `Deployment`/`Service`/`Ingress` manifests;
  the stateless FastAPI app scales horizontally, with uploads/weights on a shared volume or
  object storage (S3-compatible) instead of local disk.

## Known limitations

- The bundled HuggingFace models (`Ateeqq/ai-vs-human-image-detector`, `Organika/sdxl-detector`) require internet access on first
  run to download (~300MB) and is cached under `backend/weights/`. Without internet, the app
  automatically and transparently falls back to heuristic-only detection (verified working).
- Heuristic-only mode is less accurate than the ensemble mode; treat its verdicts as directional.
- `/batch-detect` processes images synchronously in a loop; very large batches will block the
  request until complete (see Deployment notes for the background-queue upgrade path).
