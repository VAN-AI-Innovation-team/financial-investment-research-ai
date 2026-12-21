"""Offline checks on the bundled data. Needs Pillow, no credentials or OCR engine."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from PIL import Image

BASE = Path(__file__).resolve().parents[1]


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def rows(path):
    return list(map(json.loads, path.read_text(encoding="utf-8").splitlines()))


def inspect(name, num_pages, table_count, cell_count, qa_count, base=BASE):
    root = base / name
    pages = list((root / "pages").glob("*.png"))
    check(len(pages) == num_pages, name + " pages")
    images = {f"pages/{p.name}": Image.open(p) for p in pages}
    page_digests = {hashlib.sha256(p.read_bytes()).hexdigest() for p in pages}
    check(len(page_digests) == len(pages), "Repeated page")
    tables = rows(root / "tables.jsonl")
    matrices = {t["image"]: t["rows"] for t in tables}
    check(len(matrices) == table_count, name + " tables")
    cell_rows = rows(root / "cells.jsonl")
    cells = {t["id"]: t for t in cell_rows}
    check(len(cells) == cell_count == len(cell_rows), name + " cell ids")
    crops = set()
    signatures = set()
    for cid, c in cells.items():
        check(matrices[c["image"]][c["row"]][c["col"]] == c["text"] and c["text"], cid)
        image = images[c["image"]]
        x0, y0, x1, y1 = c["bbox"]
        check(0 <= x0 < x1 <= image.width and 0 <= y0 < y1 <= image.height, cid)
        with Image.open(root / c["crop"]) as crop:
            check(crop.size == (x1-x0,y1-y0) and crop.tobytes() == image.crop(c["bbox"]).tobytes(), cid)
            signatures.add((crop.size,hashlib.sha256(crop.tobytes()).digest()))
        crops.add(c["crop"])
    qa = rows(root / "qa.jsonl")
    check(len({q["id"] for q in qa}) == len(qa) == qa_count, "QA count")
    for q in qa:
        key = q["id"]
        check(q["question"] and q["answer_raw"] and (root / q["image"]).exists(), key)
        if q.get("kind") == "chart":
            continue
        target = cells[key]
        check(all(q[a] == target[a] for a in ("image", "bbox", "page", "doc_id")), key)
        check(q["answer_raw"] == target["text"] and q.get("unit") == target.get("unit"), key)
    if name == "train":
        unique = rows(root / "ocr_unique.jsonl")
        check(len(signatures) == len(unique) == len(crops) == 2489, "deduplication")
        check({r["image"] for r in unique} == crops, "orphan crop")
        check(all(cells[u["id"]]["text"] == u["text"] and cells[u["id"]]["crop"] == u["image"]
                  for u in unique), "OCR pair mismatch")
        chart = rows(root / "chart_qa.jsonl")
        check(len(chart) == len({q["id"] for q in chart}) == 48, "chart count")
        check(all(q["image"] in images and q["unit"] and q["answer_raw"] and q["page"] == 5 for q in chart),
              "chart metadata")
        check(Counter(c["kind"] for c in cells.values()) == {"industry":280, "number":2520}, "type counts")
        check(cells["survey2023_p27_r01_c8"]["text"] == "3,203.5" and
              cells["survey2024_p27_r01_c6"]["text"] == "3,203.8", "vintage lost")
    else:
        check(sum(q["kind"] == "chart" for q in qa) == qa_count - 120, "VAN chart QA")
        for rec in tables + rows(root / "charts.jsonl"):
            with Image.open(root / rec["crop"]) as crop:
                check(crop.tobytes() == images[rec["image"]].crop(rec["bbox"]).tobytes(), rec["crop"])
        preds = rows(base / "baseline/predictions.jsonl")
        metrics = json.loads((base / "baseline/metrics.json").read_text(encoding="utf-8"))
        check(set(cells) == {p["id"] for p in preds} and len(preds) == len(cells), "OCR coverage")
        check(all(p["text"] == cells[p["id"]]["text"] for p in preds), "reference mismatch")
        for key in ["all", "text", "number", "header", "%", "%p"]:
            subset = [r for r in preds if key == "all" or r["kind"] == key or
                      (key.startswith("%") and r["kind"] == "number" and r["text"].endswith(key))]
            m = metrics[key]
            check(len(subset) == m["n"] and sum(s["match"] for s in subset) == m["correct"], key)
            check(m["cer"] == round(sum(s["edits"] for s in subset) / sum(s["characters"] for s in subset), 5), key)
    for image in images.values():
        image.close()
    print(f"OK {name}: {num_pages} pages, {cell_count} labels, {len(crops)} files", flush=True)
    return page_digests, signatures


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private", type=Path, help="로컬 van_review 및 baseline 폴더가 있는 경로")
    args = parser.parse_args()
    train = inspect("train", 22, 20, 2800, 2520)
    scores = json.loads((BASE / "baseline/metrics.json").read_text(encoding="utf-8"))
    for k in ("n", "correct", "edits", "characters"):
        check(scores["all"][k] == sum(scores[group][k] for group in ("number", "text", "header")), k)
    for group in ("all", "number", "text", "header", "%", "%p"):
        m = scores[group]
        check(m["exact_match"] == round(m["correct"] / m["n"], 5), group)
        check(m["cer"] == round(m["edits"] / m["characters"], 5), group)
    if args.private:
        size = len(rows(args.private / "van_review/qa.jsonl"))
        check(size in (120, 133), "Unexpected QA count")
        review = inspect("van_review", 4, 4, 201, size, args.private)
        check(not (train[0] & review[0] or train[1] & review[1]), "Identical image across groups")
    for folder in ("nvidia_ko_train", "reits_eval"):
        subprocess.run([sys.executable, str(BASE / folder / "prepare.py")], check=True)
    print("All checks passed.")
