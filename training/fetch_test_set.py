"""Download a labeled ground-truth test set for benchmarking.

Streams a small balanced sample from the OpenFake dataset
(https://huggingface.co/datasets/ComplexDataLab/OpenFake) into the benchmark folders:

    test_images/real/          real photographs
    test_images/ai_generated/  AI-generated images

Streaming means we never download the full 3.44 TB - only the samples requested.

OpenFake's *test* split is used by default because it holds out generators that do not
appear in its training split, so results reflect generalization rather than memorization.

Usage:
    python -m training.fetch_test_set --per-class 25
    python -m training.fetch_test_set --per-class 25 --split train --out test_images_train
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

REAL_VALUES = {"real", "human", "authentic", "0"}
FAKE_VALUES = {"fake", "ai", "synthetic", "generated", "1"}


def _label_to_class(value: object) -> str | None:
    """Map an OpenFake label to 'real' / 'ai', or None if unrecognized."""
    text = str(value).strip().lower()
    if text in REAL_VALUES:
        return "real"
    if text in FAKE_VALUES:
        return "ai"
    return None


def _pick_field(record: dict, candidates: tuple[str, ...]) -> str:
    for name in candidates:
        if name in record:
            return name
    raise KeyError(f"None of {candidates} present in record keys {list(record)}")


def main() -> int:
    parser = argparse.ArgumentParser(description="Fetch a labeled benchmark set from OpenFake.")
    parser.add_argument("--per-class", type=int, default=25, help="Images to save per class")
    parser.add_argument("--split", default="test", choices=["test", "train", "validation"])
    parser.add_argument("--out", default="test_images", help="Output root folder")
    parser.add_argument("--max-scan", type=int, default=4000, help="Max records to stream through")
    parser.add_argument("--max-dim", type=int, default=1024, help="Downscale longest side to this")
    args = parser.parse_args()

    try:
        from datasets import load_dataset
    except ImportError:
        print("The 'datasets' package is required:  pip install datasets")
        return 1
    from PIL import Image

    real_dir = Path(args.out) / "real"
    ai_dir = Path(args.out) / "ai_generated"
    real_dir.mkdir(parents=True, exist_ok=True)
    ai_dir.mkdir(parents=True, exist_ok=True)

    print(f"Streaming OpenFake '{args.split}' split (no full download)...")
    stream = load_dataset("ComplexDataLab/OpenFake", "core", split=args.split, streaming=True)

    counts = {"real": 0, "ai": 0}
    image_field: str | None = None
    label_field: str | None = None
    scanned = 0
    unrecognized: set[str] = set()

    for record in stream:
        scanned += 1
        if scanned > args.max_scan:
            print(f"\nReached --max-scan={args.max_scan}; stopping.")
            break
        if counts["real"] >= args.per_class and counts["ai"] >= args.per_class:
            break

        if image_field is None:
            image_field = _pick_field(record, ("image", "img", "picture"))
            label_field = _pick_field(record, ("label", "labels", "target", "class"))
            print(f"Fields: image='{image_field}', label='{label_field}'")

        assert label_field is not None
        cls = _label_to_class(record[label_field])
        if cls is None:
            unrecognized.add(str(record[label_field])[:40])
            continue
        if counts[cls] >= args.per_class:
            continue

        try:
            img = record[image_field]
            if not isinstance(img, Image.Image):
                continue
            img = img.convert("RGB")
            # Downscale so the benchmark isn't dominated by huge files.
            if max(img.size) > args.max_dim:
                ratio = args.max_dim / max(img.size)
                img = img.resize((int(img.width * ratio), int(img.height * ratio)))
            target = (real_dir if cls == "real" else ai_dir) / f"openfake_{cls}_{counts[cls]:03d}.jpg"
            img.save(target, "JPEG", quality=92)
        except Exception as exc:  # noqa: BLE001 - a bad row must not abort the whole fetch
            print(f"  skipped a record ({exc})")
            continue

        counts[cls] += 1
        done = counts["real"] + counts["ai"]
        print(f"\r  saved {done}/{args.per_class * 2}  (real={counts['real']}, ai={counts['ai']})",
              end="", flush=True)

    print()
    if unrecognized:
        print(f"Unrecognized label values encountered: {sorted(unrecognized)[:5]}")
    print(f"\nDone. real={counts['real']} -> {real_dir}")
    print(f"      ai  ={counts['ai']} -> {ai_dir}")

    if counts["real"] == 0 or counts["ai"] == 0:
        print("\nWARNING: one class is empty - the benchmark needs both to be meaningful.")
        return 1
    print("\nNow run:  python -m training.benchmark --api http://127.0.0.1:8002")
    return 0


if __name__ == "__main__":
    sys.exit(main())
