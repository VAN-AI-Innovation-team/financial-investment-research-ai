"""Recognize the 201 pre-segmented VAN cells without giving the recognizer their labels."""
import argparse
import concurrent.futures
from functools import partial
import hashlib
import json
import os
from pathlib import Path
import subprocess
import unicodedata


def normalize(s):
    return "".join(unicodedata.normalize("NFC", s).split())


def distance(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        row = [i]
        for j, cb in enumerate(b, 1):
            row.append(min(prev[j] + 1, row[-1] + 1, prev[j-1] + (ca != cb)))
        prev = row
    return prev[-1]


def recognize(item, *, root):
    path = root / item["crop"]
    cmd = ["tesseract", str(path), "stdout", "-l", "kor+eng", "--psm", "6"]
    result = subprocess.run(cmd, capture_output=True, timeout=30, check=True)
    pred = result.stdout.decode("utf-8").strip()
    ref, hyp = normalize(item["text"]), normalize(pred)
    return {**{k: item[k] for k in ("id", "kind", "crop", "text")}, "prediction": pred,
            "match": ref == hyp, "edits": distance(ref, hyp), "characters": len(ref)}


def score(rows):
    n = len(rows)
    correct = sum(r["match"] for r in rows)
    chars = sum(r["characters"] for r in rows)
    edits = sum(r["edits"] for r in rows)
    return dict(n=n, correct=correct, exact_match=round(correct / n, 5), edits=edits, characters=chars,
                cer=round(edits / chars, 5))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--review", type=Path, required=True, help="로컬 van_review 디렉터리")
    parser.add_argument("--out", type=Path, required=True, help="비어 있는 새 결과 폴더")
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    os.environ["OMP_THREAD_LIMIT"] = "1"
    version = subprocess.check_output(["tesseract", "--version"], text=True).splitlines()[0]
    items = list(map(json.loads, (args.review / "cells.jsonl").read_text(encoding="utf-8").splitlines()))
    with concurrent.futures.ThreadPoolExecutor(max_workers=args.workers) as pool:
        results = list(pool.map(partial(recognize, root=args.review), items))
    args.out.mkdir(parents=True, exist_ok=False)
    with (args.out / "predictions.jsonl").open("w", encoding="utf-8") as f:
        for record in results:
            print(json.dumps(record, ensure_ascii=False), file=f)
    scores = dict(engine=version, language="kor+eng", psm=6, dpi=216, normalization="NFC, remove whitespace",
                  all=score(results))
    for kind in ("header", "number", "text"):
        scores[kind] = score([r for r in results if r["kind"] == kind])
    for suffix in ("%p", "%"):
        scores[suffix] = score([r for r in results if r["kind"] == "number" and r["text"].endswith(suffix)])
    if os.environ.get("TESSDATA_PREFIX"):
        scores["weights_sha256"] = {
            lang: hashlib.sha256((Path(os.environ["TESSDATA_PREFIX"]) / (lang + ".traineddata")).read_bytes()).hexdigest()
            for lang in ("kor", "eng")}
    (args.out / "metrics.json").write_text(json.dumps(scores, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(scores)
