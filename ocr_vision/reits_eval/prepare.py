"""Verify the included 9 pages, or rebuild a separate copy from pinned upstream data."""
import argparse
import collections
import csv
import hashlib
import json
from pathlib import Path
import subprocess
from urllib.parse import quote
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parent
REV = "e94ba5be6b3c6ec4fed85b0789fc73395f6930fb"
BASE = "https://huggingface.co/datasets/ONTHEIT/KDoc-OCRBench-V2/resolve/" + REV + "/"
TYPES = {"tables": ("table", 689), "text_present": ("present", 54), "header_footer_tests": ("absent", 4)}
NAMES = {f"국토교통부_리츠정보_투자보고서{doc} {p}.pdf" for doc, pages in [(1,[3,8,40,41,54]), (2,[3,90]), (3,[47,48])] for p in pages}


def check(condition, message):
    if not condition:
        raise ValueError(message)


# Each question is linked to a benchmark cell. Units and period were checked on page images.
QUESTIONS = [
    (1, 3, 12, "2026년 1월 31일 기준 자산총계는 얼마인가?", "33,727,401,761", "원"),
    (1, 3, 16, "2025년 7월 31일 기준 부채총계는 얼마인가?", "24,904,252,514", "원"),
    (1, 40, 6, "제11기 기말 현금및현금성자산은 얼마인가?", "620,479,181", "원"),
    (1, 40, 22, "제10기 기말 비유동자산은 얼마인가?", "33,248,668,128", "원"),
    (1, 41, 91, "제11기 당기누적 영업이익은 얼마인가?", "121,417,534", "원"),
    (1, 41, 128, "제11기 당기누적 당기순이익(손실)은 얼마인가?", "(480,644,705)", "원"),
    (1, 54, 24, "단기차입금 중 신한캐피탈의 이자율은 얼마인가?", "6.00", "%"),
    (1, 54, 32, "단기차입금의 당기말 소계는 얼마인가?", "24,100,000", "천원"),
    (1, 8, 11, "부동산 관련 항목의 전기말 비율은 얼마인가?", "98.77%", "%"),
    (1, 8, 12, "부동산 관련 항목의 당기말 자산총액은 얼마인가?", "32,998", "백만원"),
    (2, 3, 15, "2026년 1월 31일 기준 부채총계는 얼마인가?", "461,603,403,036", "원"),
    (2, 3, 19, "2025년 10월 31일 기준 자본총계는 얼마인가?", "406,545,673,447", "원"),
    (2, 90, 81, "감사참여자 전체의 당기 투입 시간 합계는 얼마인가?", "296", "시간"),
    (2, 90, 82, "감사참여자 전체의 전기 투입 시간 합계는 얼마인가?", "307", "시간"),
    (3, 47, 44, "장기차입금 표에서 운전자금대출의 이자율은 얼마인가?", "4.74", "%"),
    (3, 47, 58, "장기차입금 표의 당분기말 유동성장기차입금 차감액은 어떻게 표시되어 있는가?", "(51,795,000)", "천원"),
    (3, 48, 4, "당분기말 1주당 금액은 얼마인가?", "5,000원", "원"),
    (3, 48, 8, "당분기말 발행한 보통주식은 몇 주인가?", "384,000주", "주"),
]


def make_qa(root):
    cells = {r["id"]: r for r in map(json.loads, (root/"tables.jsonl").read_text(encoding="utf-8").splitlines())}
    rows = []
    for i, (doc, page, idx, q, value, unit) in enumerate(QUESTIONS, 1):
        key = f"국토교통부_리츠정보_투자보고서{doc} {page}_pg1_table_{idx:03d}"
        check(cells[key]["cell"] == value, f"Cell mismatch {key}")
        rows.append({"id": f"reits-{i:02d}", "pdf": cells[key]["pdf"], "page": 1, "split": "eval",
                     "question": q, "answer_raw": value, "unit": unit, "source_cell_id": key})
    return "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)


def checksums(root):
    files = [root/"licenses.csv", root/"manifest.csv", root/"qa.jsonl"] + [root/(s+".jsonl") for s in TYPES] + list((root/"pdfs").glob("*.pdf"))
    return "".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(root).as_posix()}\n" for p in sorted(files))


def build(dst, cache):
    def get(file):
        if cache:
            return (cache / file).read_bytes()
        with urlopen(BASE + quote(file), timeout=120) as r:
            return r.read()

    dst.mkdir(parents=True, exist_ok=True)
    (dst/"pdfs").mkdir()
    lic = [row for row in csv.DictReader(get("licenses.csv").decode("utf-8-sig").splitlines()) if row["filename"] in NAMES]
    check(len(lic) == 9 and {x["filename"] for x in lic} == NAMES, "Missing license rows")
    check(all(x["license"] == "이용허락범위 제한없음" for x in lic), "License changed")
    with (dst/"licenses.csv").open("w", encoding="utf-8", newline="") as f:
        out = csv.DictWriter(f, fieldnames=list(lic[0]))
        out.writeheader()
        out.writerows(lic)
    counts = {s:collections.Counter() for s in TYPES}
    for name in TYPES:
        with (dst/(name+".jsonl")).open("wb") as f:
            for raw in get(name+".jsonl").splitlines():
                row = json.loads(raw)
                if row["pdf"] in NAMES:
                    f.write(raw + b"\n")
                    counts[name][row["pdf"]] += 1
    with (dst/"manifest.csv").open("w", encoding="utf-8-sig", newline="") as f:
        out = csv.writer(f)
        out.writerow(["pdf", "split", "group", "text_extractable", *TYPES, "pdf_bytes", "sha256", "download_url"])
        for name in sorted(NAMES):
            file = "pdfs/" + name
            pdf = get(file)
            check(pdf.startswith(b"%PDF-"), f"Invalid PDF {file}")
            (dst/file).write_bytes(pdf)
            txt = subprocess.check_output(["pdftotext", str(dst/file), "-"]).strip()
            group = name.rsplit(" ", 1)[0]
            out.writerow([name, "eval", group, int(bool(txt)), *(counts[s][name] for s in TYPES),
                          len(pdf), hashlib.sha256(pdf).hexdigest(), BASE+quote(file)])
    (dst/"qa.jsonl").write_text(make_qa(dst), encoding="utf-8")
    (dst/"SHA256SUMS").write_text(checksums(dst), encoding="utf-8")


def verify(root):
    check(checksums(root) == (ROOT/"SHA256SUMS").read_text(encoding="utf-8"), "Checksum mismatch")
    check({p.name for p in (root/"pdfs").glob("*.pdf")} == NAMES, "Unexpected PDF list")
    with (root/"manifest.csv").open(encoding="utf-8-sig", newline="") as f:
        manifest = list(csv.DictReader(f))
    check(len(manifest) == 9 and {row["pdf"] for row in manifest} == NAMES, "Bad manifest")
    check(sum(int(row["text_extractable"]) for row in manifest) == 6, "Text-layer flags changed")
    ids = set()
    for name, (kind, expected) in TYPES.items():
        counts = collections.Counter()
        for line in (root/(name+".jsonl")).read_text(encoding="utf-8").splitlines():
            row = json.loads(line)
            check(row["type"] == kind and row["page"] == 1 and row["checked"] == "verified", "Wrong type or status")
            check(row["pdf"] in NAMES and row["id"] not in ids, "Missing page or duplicate ID")
            counts[row["pdf"]] += 1
            ids.add(row["id"])
        check(sum(counts.values()) == expected, "Unexpected count")
        check(all(counts[r["pdf"]] == int(r[name]) and r["split"] == "eval" for r in manifest), "Counts disagree")
        print(f"{name} = {expected}")
    check((root/"qa.jsonl").read_text(encoding="utf-8") == make_qa(root), "Bad QA rows")
    print(f"OK. {len(NAMES)} PDF pages, {len(ids)} distinct checks.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rebuild", type=Path, help="Output directory for fresh copy. Requires Poppler pdftotext.")
    parser.add_argument("--cache", type=Path, help="Optional upstream snapshot path for offline rebuild.")
    args = parser.parse_args()
    if args.rebuild:
        if args.rebuild.exists() and any(args.rebuild.iterdir()):
            parser.error("Use an empty destination to avoid overwriting files.")
        build(args.rebuild, args.cache)
    verify(args.rebuild or ROOT)
