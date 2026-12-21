"""Build two independent document groups. No model inference, external uploads or API keys."""
import argparse
import hashlib
import html
import json
import math
import re
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from urllib.request import urlopen

import pymupdf as pdf
from PIL import Image

SCALE = 3  # 216 dpi
VAN_SHA = "0fbb5ea203cb36ef73e1462e437de1669f70a466420c8ccddc74bbcc6fc29a46"
PUBLIC = {
    2023: ("통계청", "2024-12-18", 434236, 3, {
        "pdf": (7, "50e574cd08f6faa22425ba4b2482f0ee6f9395ef37958dc2849c10fafa2ad67e"),
        "hwpx": (9, "329202f044b4b0184694630a3bcd9a5a92696ba1850fe7e105849500d303818a")}),
    2024: ("국가데이터처", "2025-12-16", 442417, 2, {
        "pdf": (12, "bf5b8b5a714af505e9d3130070e35e553fd22798e5a6b841c2297b7247557978"),
        "hwpx": (11, "0221b7a22681ee646a871dc86c44c9444b70d29e0562b28e77e9d009573bb414")}),
}
METRICS = {
    23: ("기업수", "개"), 24: ("종사자수", "천명"), 25: ("상용근로자수", "천명"),
    26: ("기업당 상용근로자수", "명"), 27: ("매출액", "조원"), 28: ("기업당 매출액", "억원"),
    29: ("법인세 차감전 순이익", "조원"), 30: ("매출액 천원당 법인세 차감전 순이익", "원"),
    32: ("국내 자회사수", "개"), 33: ("국외 자회사수", "개"),
}


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def compact(s):
    return "".join(s.split())


def write_jsonl(root, name, rows):
    with (root / name).open("w", encoding="utf-8") as out:
        for row in rows:
            print(json.dumps(row, ensure_ascii=False), file=out)


def render(page, root, name):
    pix = page.get_pixmap(matrix=pdf.Matrix(SCALE, SCALE), alpha=False)
    image = Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    image.save(root / name)
    return image


def pixels(bbox, w, h, pad=0):
    x0, y0, x1, y1 = (v * SCALE for v in bbox)
    box = [max(0, math.floor(x0)-pad), max(0, math.floor(y0)-pad),
           min(w, math.ceil(x1)+pad), min(h, math.ceil(y1)+pad)]
    require(box[2] > box[0] and box[3] > box[1], box)
    return box


def table_html(rows):
    def row_html(row, tag):
        return "<tr>" + "".join(f"<{tag}>{html.escape(text).replace(chr(10), '<br>')}</{tag}>" for text in row) + "</tr>"
    return "<table><thead>" + row_html(rows[0], "th") + "</thead><tbody>" + "".join(
        row_html(r, "td") for r in rows[1:]) + "</tbody></table>"


def load_public(cache, year):
    agency, issued, list_no, section, spec = PUBLIC[year]
    info = dict(doc_id=f"survey{year}", publisher=agency, published=issued,
                title=f"{year}년 기업활동조사 결과(잠정)", license="공공누리 제1유형",
                article=f"https://mods.go.kr/board.es?act=view&bid=234&list_no={list_no}&mid=a10301010000")
    inputs = {}
    for ext, (seq, digest) in spec.items():
        url = f"https://mods.go.kr/boardDownload.es?bid=234&list_no={list_no}&seq={seq}"
        file = cache / f"stat{year}.{ext}"
        if file.is_file():
            data = file.read_bytes()
        else:
            with urlopen(url, timeout=60) as response:
                data = response.read()
        require(sha(data) == digest, f"다른 버전이므로 중단합니다. {url}")
        if not file.exists():
            file.write_bytes(data)
        inputs[ext] = file
        info[ext] = dict(url=url, sha256=digest)
    xml_file = f"Contents/section{section}.xml"
    with zipfile.ZipFile(inputs["hwpx"]) as z:
        tables = ET.fromstring(z.read(xml_file)).findall(".//{*}tbl")
    info["hwpx"]["xml"] = xml_file
    return pdf.open(inputs["pdf"]), tables, info


def match_cells(page, pg, table, year):
    # These templates each have a two-line header, 14 industry rows and 9 numeric columns.
    data = [[compact("".join(c.itertext())) for c in r.findall("./{*}tc")] for r in table.findall("./{*}tr")]
    body = [(n, r) for n, r in enumerate(data[2:], 3) if any(r)]
    dates = [str(i) for i in range(year-4, year+1)]
    require([s for s in data[0][1:] if s] == dates and len(set(data[1])) == 1, (year, pg, "header"))
    metric, unit = METRICS[pg]
    if pg == 24 and year == 2023:
        metric = "총종사자수"
    header = compact(page.get_text(clip=pdf.Rect(0, 40, 590, 155)))
    require(compact(metric) in header and f"단위:{unit}" in header and all(d in header for d in dates)
            and data[1][0] in header, (year, pg, header))
    fields = [(dates[0], "값", unit)]
    for d in dates[1:]:
        delta = data[1][0]
        fields.extend([(d, "값", unit), (d, delta, "%" if delta == "증감률" else unit)])
    chars = [c for b in page.get_text("rawdict", flags=0)["blocks"] for line in b["lines"]
             for span in line["spans"] for c in span["chars"]
             if 155 < c["bbox"][1] < (692 if pg == 30 else 730) and not c["c"].isspace()]
    nums = [c for c in chars if c["c"] in "0123456789,.-" and c["bbox"][0] > 148]
    bands = []
    for c in sorted(nums, key=lambda a: a["bbox"][1]):
        if not bands or c["bbox"][1] > bands[-1][0]["bbox"][1] + 4:
            bands.append([])
        bands[-1].append(c)
    require(len(bands) == len(body) == 14, (year, pg, "row count"))
    matrix = [["산업분류"] + [f"{d}년 {m} ({u})" for d, m, u in fields]]
    cells = []
    for row_num, (band, (xml_row, row)) in enumerate(zip(bands, body), 1):
        band.sort(key=lambda g: g["bbox"][0])
        left = [c for c in chars if abs(c["bbox"][1]-band[0]["bbox"][1]) < 14 and
                c["bbox"][0] < band[0]["bbox"][0]]
        require(len(row) == 10 and all(row), (year, pg, row_num, "column count"))
        pos = 0
        for col_num, text in enumerate(row):
            if col_num == 0:
                part = left
            else:
                part = band[pos:pos+len(text)]
                pos += len(text)
            require("".join(c["c"] for c in part) == text, (year, pg, row_num, col_num, text))
            region = pdf.Rect(part[0]["bbox"])
            for ch in part[1:]:
                region |= pdf.Rect(ch["bbox"])
            entry = dict(row=row_num, col=col_num, hwpx_row=xml_row, text=text, industry=row[0],
                         kind="number" if col_num else "industry", pdf_rect=list(region))
            if col_num:
                d, m, u = fields[col_num-1]
                entry.update(period=int(d), field=m, unit=u)
            cells.append(entry)
        require(pos == len(band), (year, pg, row_num, "extra glyphs"))
        matrix.append(row)
    return metric, matrix, cells


# Read directly from the labels printed on the raster infographic, including rounding.
# The line chart and sector bars share a page. Never substitute a more precise table value.
CHART_LABELS = {
    2023: {
        "매출액": ["2,440", "2,360", "2,760", "3,238", "3,204"],
        "법인세 차감전 순이익": ["102", "98", "222", "197", "151"],
        "sectors": [("1,866", "94"), ("526", "17"), ("221", "5"), ("179", "13"), ("144", "9")],
        "growth": ["-1.1", "-23.6", "8.8", "-0.7"]},
    2024: {
        "매출액": ["2,360", "2,760", "3,238", "3,204", "3,371"],
        "법인세 차감전 순이익": ["98", "222", "197", "151", "182"],
        "sectors": [("1,973", "124"), ("541", "15"), ("215", "5"), ("188", "14"), ("168", "12")],
        "growth": ["5.2", "20.6", "21.4", "-1.7"]},
}


def chart_tasks(doc, root, year, info):
    image = f"pages/survey{year}_p05.png"
    render(doc[4], root, image)
    ref = CHART_LABELS[year]
    result = []

    def add(region, q, value, unit):
        result.append(dict(doc_id=info["doc_id"], published=info["published"], page=5, image=image,
                           id=f"survey{year}_p05_q{len(result)+1:02}", region=region, question=q,
                           answer_raw=value, unit=unit))

    metrics = ["매출액", "법인세 차감전 순이익"]
    for metric in metrics:
        for d, value in enumerate(ref[metric], year-4):
            add("왼쪽 가운데", f"왼쪽 추이 그래프의 {d}년 {metric} 표기값과 단위는 무엇인가요?", value, "조원")
    for sector, values in zip(["제조업", "도소매업", "건설업", "정보통신업", "운수창고업"], ref["sectors"]):
        for metric, value in zip(metrics, values):
            add("오른쪽 가운데", f"오른쪽 산업별 그래프에서 {sector}의 {metric} 막대에 표시된 금액과 단위는 무엇인가요?", value, "조원")
    for metric, value in zip(metrics + ["연구개발비", "자회사 보유 기업수"], ref["growth"]):
        add("상단", f"맨 위 기업활동 현황에서 {metric}의 전년 대비 증감률은 얼마인가요?", value, "%")
    return result


def public_set(root, cache):
    root.mkdir(parents=True, exist_ok=False)
    (root / "pages").mkdir()
    (root / "crops").mkdir()
    sources, tables, ocr, vqa, seen = [], [], [], [], {}
    chart_qa = []
    for year in PUBLIC:
        doc, xml, info = load_public(cache, year)
        sources.append(info)
        chart_qa.extend(chart_tasks(doc, root, year, info))
        for pg in METRICS:
            page = doc[pg-1]
            table_id = f'survey{year}_p{pg}'
            fname = f"pages/{table_id}.png"
            img = render(page, root, fname)
            metric, rows, cells = match_cells(page, pg, xml[pg+20], year)
            common = dict(doc_id=info["doc_id"], published=info["published"], page=pg, image=fname, metric=metric)
            tables.append(dict(**common, id=table_id, width=img.width, height=img.height,
                               hwpx_table_index0=pg+20, rows=rows, normalized_html=table_html(rows)))
            for cell in cells:
                key = f'{table_id}_r{cell["row"]:02}_c{cell["col"]}'
                bounds = pixels(cell.pop("pdf_rect"), *img.size, pad=3)
                crop = img.crop(bounds)
                # One physical file per unique pixel array. Keep every coordinate for page tasks.
                digest = sha(str(crop.size).encode() + crop.tobytes())
                if digest not in seen:
                    crop.save(root / f"crops/{key}.png")
                    seen[digest] = (key, cell["text"])
                first, value = seen[digest]
                require(value == cell["text"], f"Conflicting labels {key}")
                ocr.append(dict(**common, **cell, id=key, bbox=bounds, crop=f"crops/{first}.png", unique=key == first))
                if cell["kind"] == "number":
                    field = cell["field"]
                    name = cell["industry"].rstrip("*")
                    target = metric if field == "값" else f"{metric}의 전년 대비 {field}"
                    q = f'표에서 {name}의 {cell["period"]}년 {target} 항목을 읽어 표기된 수치와 단위를 답하세요.'
                    vqa.append(dict(**common, id=key, question=q, answer_raw=cell["text"], unit=cell["unit"],
                                    bbox=bounds, row=cell["row"], col=cell["col"]))
        doc.close()
    write_jsonl(root, "sources.jsonl", sources)
    write_jsonl(root, "chart_qa.jsonl", chart_qa)
    write_jsonl(root, "tables.jsonl", tables)
    write_jsonl(root, "cells.jsonl", ocr)
    write_jsonl(root, "ocr_unique.jsonl", [dict(id=r["id"], image=r["crop"], text=r["text"]) for r in ocr if r["unique"]])
    write_jsonl(root, "qa.jsonl", vqa)
    print(f"train {len(tables)} tables, {len(ocr)} matched cells / {len(seen)} distinct crops, {len(vqa)} table QA + {len(chart_qa)} chart QA")


def local_set(root, file, labels):
    require(sha(file.read_bytes()) == VAN_SHA, "예상한 VAN 리포트와 다릅니다.")
    descriptions, chart_questions = {}, []
    if labels:
        # 그림에 관한 수작업 주석은 배포본 밖에서 읽는다.
        descriptions = {r["crop"]: r["description"] for r in
                        map(json.loads, (labels / "charts.jsonl").read_text(encoding="utf-8").splitlines())}
        chart_questions = [r for r in map(json.loads, (labels / "qa.jsonl").read_text(encoding="utf-8").splitlines())
                           if r["kind"] == "chart"]
        require(len(descriptions) == 4 and len(chart_questions) == 13, "차트 주석 개수 불일치")
    root.mkdir(parents=True, exist_ok=False)
    for folder in ("pages", "tables", "charts", "crops"):
        (root / folder).mkdir()
    tables, charts, cells, qa = [], [], [], []
    with pdf.open(file) as doc:
        for pg, page in enumerate(doc, 1):
            base = dict(doc_id="van_20261130", page=pg, image=f"pages/van_p{pg}.png")
            img = render(page, root, base["image"])
            found = page.find_tables()
            require(len(found.tables) == 1, pg)
            t = found.tables[0]
            rows = t.extract()
            require((len(rows), len(rows[0])) == [(11,3),(8,7),(9,7),(7,7)][pg-1], pg)
            box = pixels(t.bbox, *img.size, pad=2)
            table_path = f"tables/van_p{pg}.png"
            img.crop(box).save(root / table_path)
            tables.append(dict(**base, bbox=box, crop=table_path, rows=rows, html=table_html(rows)))
            for r, row in enumerate(rows):
                for c, text in enumerate(row):
                    key = f"van_p{pg}_r{r:02}_c{c}"
                    bounds = pixels(t.rows[r].cells[c], *img.size)
                    crop = f"crops/{key}.png"
                    img.crop(bounds).save(root / crop)
                    kind = "header" if r == 0 else "number" if re.fullmatch(r"[+-]?[0-9]+(?:\.[0-9]+)?(?:%p?)?", text) else "text"
                    cells.append(dict(**base, id=key, row=r, col=c, text=text, kind=kind, bbox=bounds, crop=crop))
                    if r and c and pg >= 2 and text != "–":
                        question = f"‘{row[0]}’ 행과 ‘{rows[0][c]}’ 열이 만나는 셀을 기호까지 그대로 읽으세요."
                        qa.append(dict(**base, id=key, kind="table", question=question, answer_raw=text, bbox=bounds))
            for image in page.get_image_info():
                idx = len(charts)
                path = f"charts/van_fig{idx+1}.png"
                bounds = pixels(image["bbox"], *img.size)
                img.crop(bounds).save(root / path)
                charts.append(dict(**base, id=f"fig{idx+1}", bbox=bounds, crop=path,
                                   description=descriptions.get(path, "")))
                for question in chart_questions:
                    if question["image"] == path:
                        require(question["page"] == pg and question["doc_id"] == base["doc_id"],
                                "차트와 주석 페이지 불일치")
                        qa.append(question)
    require(len(charts) == 4 and len(qa) == 120 + len(chart_questions), "표 또는 그림 주석 개수 불일치")
    write_jsonl(root, "cells.jsonl", cells)
    write_jsonl(root, "tables.jsonl", tables)
    write_jsonl(root, "charts.jsonl", charts)
    write_jsonl(root, "qa.jsonl", qa)
    print(f"van_review {len(tables)} tables, {len(cells)} cells, {len(charts)} figures, {len(qa)} QA")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True, help="새 결과 디렉터리")
    parser.add_argument("--cache", type=Path, help="stat2023.pdf 등 원본을 저장하는 디렉터리")
    parser.add_argument("--van", type=Path, help="로컬에서만 처리할 내부 리포트 PDF")
    parser.add_argument("--labels", type=Path, help="선택 사항. 내부 charts.jsonl과 qa.jsonl이 있는 폴더")
    parser.add_argument("--only", choices=["train", "van_review"], default="train")
    args = parser.parse_args()
    if args.only == "train":
        if args.van or args.labels:
            parser.error("내부 자료는 --only van_review 옵션과 함께 사용하세요.")
        cache = args.cache or args.out / "sources"
        cache.mkdir(exist_ok=True, parents=True)
        public_set(args.out / "train", cache)
    else:
        if not args.van:
            parser.error("내부 점검에는 --van PDF가 필요합니다.")
        local_set(args.out / "van_review", args.van, args.labels)
