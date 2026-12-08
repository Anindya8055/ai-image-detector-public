"""Measure the running detector's real accuracy against your own labeled images.

Point it at two folders of ground-truth images and it reports accuracy, precision, recall,
F1, and a confusion matrix over the live `/detect` endpoint - i.e. the full ensemble exactly
as the app runs it, not an isolated model.

Layout expected (paths configurable):

    test_images/real/          # images you know are real photographs/human-made
    test_images/ai_generated/  # images you know are AI-generated

Usage (with the backend running):

    python -m training.benchmark --api http://127.0.0.1:8002
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

import urllib.error
import urllib.request

IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff"}

# Verdicts the app can return, grouped into the binary decision we score against.
AI_VERDICTS = {"AI Generated"}
HUMAN_VERDICTS = {"Human"}
# "AI Edited" and "Unknown" are deliberately NOT forced into a bucket - they are reported
# separately, because scoring an honest "Unknown" as a wrong answer would misrepresent it.


@dataclass
class Outcome:
    true_label: str  # "ai" | "human"
    predicted: str  # "ai" | "human" | "unclear"
    verdict: str
    ai_probability: float
    confidence: float
    filename: str
    error: str | None = None


@dataclass
class Totals:
    tp: int = 0  # correctly called AI
    tn: int = 0  # correctly called human
    fp: int = 0  # real image wrongly called AI
    fn: int = 0  # AI image wrongly called human
    unclear: int = 0
    errors: int = 0
    outcomes: list[Outcome] = field(default_factory=list)


def _post_image(api_base: str, path: Path, timeout: float, max_retries: int = 6) -> dict:
    """POST one image to /detect as multipart/form-data using only the stdlib.

    The backend rate-limits requests (RATE_LIMIT_PER_MINUTE), which a fast benchmark loop
    trips easily. A 429 is a throttle signal, not a detector failure, so back off and retry
    rather than recording it as an error - otherwise the reported accuracy is computed over
    an arbitrary subset of the test set.
    """
    boundary = "----veritas-benchmark-boundary"
    data = path.read_bytes()
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{path.name}"\r\n'
        f"Content-Type: application/octet-stream\r\n\r\n"
    ).encode() + data + f"\r\n--{boundary}--\r\n".encode()

    last_error: Exception | None = None
    for attempt in range(max_retries):
        req = urllib.request.Request(
            f"{api_base.rstrip('/')}/detect",
            data=body,
            headers={"Content-Type": f"multipart/form-data; boundary={boundary}"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                return json.loads(resp.read().decode())
        except urllib.error.HTTPError as exc:
            last_error = exc
            if exc.code != 429:
                raise
            wait = min(2.0 * (attempt + 1), 20.0)
            print(f"[throttled, waiting {wait:.0f}s] ", end="", flush=True)
            time.sleep(wait)
    raise last_error if last_error else RuntimeError("retries exhausted")


def _classify(verdict: str) -> str:
    if verdict in AI_VERDICTS:
        return "ai"
    if verdict in HUMAN_VERDICTS:
        return "human"
    return "unclear"


def _collect(folder: Path) -> list[Path]:
    if not folder.is_dir():
        return []
    return sorted(p for p in folder.iterdir() if p.suffix.lower() in IMAGE_SUFFIXES)


def run_folder(
    api: str, folder: Path, true_label: str, totals: Totals, timeout: float, delay: float = 0.0
) -> None:
    files = _collect(folder)
    if not files:
        print(f"  (no images found in {folder})")
        return

    for i, path in enumerate(files, 1):
        print(f"  [{i}/{len(files)}] {path.name} ... ", end="", flush=True)
        if delay:
            time.sleep(delay)
        try:
            result = _post_image(api, path, timeout)
        except (urllib.error.URLError, urllib.error.HTTPError, TimeoutError, OSError) as exc:
            totals.errors += 1
            totals.outcomes.append(
                Outcome(true_label, "unclear", "ERROR", 0.0, 0.0, path.name, str(exc))
            )
            print(f"ERROR ({exc})")
            continue

        verdict = str(result.get("verdict", "Unknown"))
        predicted = _classify(verdict)
        outcome = Outcome(
            true_label=true_label,
            predicted=predicted,
            verdict=verdict,
            ai_probability=float(result.get("ai_probability", 0.0)),
            confidence=float(result.get("confidence", 0.0)),
            filename=path.name,
        )
        totals.outcomes.append(outcome)

        if predicted == "unclear":
            totals.unclear += 1
        elif true_label == "ai":
            if predicted == "ai":
                totals.tp += 1
            else:
                totals.fn += 1
        else:
            if predicted == "human":
                totals.tn += 1
            else:
                totals.fp += 1

        mark = "OK " if predicted == true_label else ("?? " if predicted == "unclear" else "MISS")
        print(f"{mark} {verdict} (ai={outcome.ai_probability:.2f}, conf={outcome.confidence:.2f})")


def report(totals: Totals) -> None:
    decided = totals.tp + totals.tn + totals.fp + totals.fn
    print("\n" + "=" * 62)
    print("RESULTS")
    print("=" * 62)

    if decided == 0:
        print("No decisive verdicts were produced - cannot compute accuracy.")
        if totals.unclear:
            print(f"{totals.unclear} image(s) returned Unknown/AI Edited.")
        if totals.errors:
            print(f"{totals.errors} image(s) failed with an error.")
        return

    accuracy = (totals.tp + totals.tn) / decided
    precision = totals.tp / (totals.tp + totals.fp) if (totals.tp + totals.fp) else 0.0
    recall = totals.tp / (totals.tp + totals.fn) if (totals.tp + totals.fn) else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0

    print(f"Decisive predictions : {decided}")
    print(f"Unclear (Unknown/Edited): {totals.unclear}   Errors: {totals.errors}")
    print()
    print(f"Accuracy  : {accuracy:.1%}")
    print(f"Precision : {precision:.1%}  (of images called AI, how many really were)")
    print(f"Recall    : {recall:.1%}  (of real AI images, how many were caught)")
    print(f"F1        : {f1:.3f}")
    print()
    print("Confusion matrix (decisive only):")
    print("                  predicted AI   predicted Human")
    print(f"  actual AI    :  {totals.tp:>10}   {totals.fn:>15}")
    print(f"  actual Human :  {totals.fp:>10}   {totals.tn:>15}")

    if totals.fp:
        print(f"\nFalse positives (real images called AI) - {totals.fp}:")
        for o in totals.outcomes:
            if o.true_label == "human" and o.predicted == "ai":
                print(f"  - {o.filename} (ai={o.ai_probability:.2f}, conf={o.confidence:.2f})")
    if totals.fn:
        print(f"\nFalse negatives (AI images called real) - {totals.fn}:")
        for o in totals.outcomes:
            if o.true_label == "ai" and o.predicted == "human":
                print(f"  - {o.filename} (ai={o.ai_probability:.2f}, conf={o.confidence:.2f})")


def main() -> int:
    parser = argparse.ArgumentParser(description="Benchmark the detector against labeled images.")
    parser.add_argument("--api", default="http://127.0.0.1:8002", help="Backend base URL")
    parser.add_argument("--root", default="test_images", help="Folder holding real/ and ai_generated/")
    parser.add_argument("--real-dir", default="real")
    parser.add_argument("--ai-dir", default="ai_generated")
    parser.add_argument("--timeout", type=float, default=120.0, help="Per-image timeout (seconds)")
    parser.add_argument("--delay", type=float, default=2.1,
                        help="Seconds between requests, to stay under the backend rate limit")
    args = parser.parse_args()

    root = Path(args.root)
    real_dir, ai_dir = root / args.real_dir, root / args.ai_dir

    if not real_dir.is_dir() and not ai_dir.is_dir():
        print(f"Neither {real_dir} nor {ai_dir} exists.\n")
        print("Create them and add ground-truth images, e.g.:")
        print(f"  {real_dir}\\   <- photos you know are real")
        print(f"  {ai_dir}\\   <- images you know are AI-generated")
        return 1

    try:
        with urllib.request.urlopen(f"{args.api.rstrip('/')}/health", timeout=30) as resp:
            health = json.loads(resp.read().decode())
        print(f"Backend OK. Active models: {', '.join(health.get('active_models', [])) or 'none'}\n")
    except Exception as exc:  # noqa: BLE001
        print(f"Cannot reach backend at {args.api}: {exc}")
        print("Start it first, then rerun.")
        return 1

    totals = Totals()
    started = time.time()

    print(f"Scoring REAL images from {real_dir}:")
    run_folder(args.api, real_dir, "human", totals, args.timeout, args.delay)
    print(f"\nScoring AI images from {ai_dir}:")
    run_folder(args.api, ai_dir, "ai", totals, args.timeout, args.delay)

    report(totals)
    print(f"\nElapsed: {time.time() - started:.1f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
