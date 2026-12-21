# VAN 문서 데이터 사용법

[공개 학습 표본](train/NOTICE.md), [한국어 합성 OCR](nvidia_ko_train/README.md), [리츠 평가 자료](reits_eval/README.md)는 저장소에 포함돼 있다. [원본 다운로드 및 신청 조건](DOWNLOADS.md)을 먼저 확인한다. 내부 리포트와 그 파생 자료는 저장소에 포함하지 않았다.

## 첫 번째 샘플 확인

`ocr_vision`에서 실행한다. 각 JSONL의 경로는 해당 파일이 놓인 폴더 기준이다. 문자열로 저장한 금액·소수·기호를 숫자형으로 일괄 변환하지 않는다.

```python
import json
from pathlib import Path
from PIL import Image

for name in ["ocr_unique", "qa", "chart_qa"]:
    index = Path("train") / (name + ".jsonl")
    with index.open(encoding="utf-8") as f:
        item = json.loads(next(f))
    with Image.open(index.parent / item["image"]) as image:
        print(name, image.size, item.get("question", "이미지 전사"),
              item.get("text", item.get("answer_raw")), item.get("unit", ""))
```

| 파일 | 입력 → 정답 | 해석 |
|---|---|---|
| [train/ocr_unique.jsonl](train/ocr_unique.jsonl) | `image` → `text` | 픽셀 크기와 RGB 바이트가 같은 이미지 311건을 중복 제거했다. OCR 인식용이다. |
| [train/cells.jsonl](train/cells.jsonl) | `image` → `bbox`, `text` | 2,800개 위치를 모두 보존했다. `crop`은 동일 이미지 최초 파일을 참조할 수 있다. 출처는 파일명 대신 `doc_id`로 찾는다. |
| [train/tables.jsonl](train/tables.jsonl) | `image` → `rows`, `normalized_html` | 표 제목은 `metric`, 첫 행은 연도와 단위를 합친 머리글이다. 원문 병합 구조를 그대로 재현하지 않는다. |
| [train/qa.jsonl](train/qa.jsonl) | `image`와 `question` → `answer_raw`, `unit` | 표의 숫자 셀당 1문항. 자동 생성한 질문이다. `id`로 원래 셀을 찾는다. |
| [train/chart_qa.jsonl](train/chart_qa.jsonl) | `image`와 `question` → `answer_raw`, `unit` | 두 인포그래픽의 화면 표기값을 확인해 작성했다. `region`은 영역 설명이다. |
| 로컬 전용 `van_review/cells.jsonl` | `crop` → `text` | 팀 리포트의 PDF 텍스트층에서 자동 추출했다. 페이지에서 차트 안의 글자는 이 파일에 포함되지 않는다. |
| 로컬 전용 `van_review/qa.jsonl` | `image`와 `question` → `answer_raw` | 표 질문의 입력은 전체 쪽, 차트 질문은 차트 조각이다. `kind`로 구분한다. |
| [reits_eval/qa.jsonl](reits_eval/qa.jsonl) | `pdfs/` 아래의 `pdf`와 `question` → `answer_raw`, `unit` | 각 PDF의 1쪽을 렌더링한다. `source_cell_id`가 배포 원주석을 가리킨다. |
| [nvidia_ko_train/train.jsonl](nvidia_ko_train/train.jsonl) | `image` → `text`, `annotations` | 배포자의 합성 이미지와 주석이다. [독립 좌표 규격](nvidia_ko_train/README.md)에 유의한다. |

`train`과 `van_review`의 페이지는 PDF 순서상 1쪽부터 센다. 표의 행·열은 0부터 센다. `bbox`는 해당 페이지 PNG의 왼쪽 위 원점에서 오른쪽과 아래로 증가하는 픽셀 좌표 `[x0, y0, x1, y1]`이며 끝 좌표는 포함하지 않는다. 공개 표는 글자 외곽에 3픽셀 여유를 더했다. VAN 표는 셀 전체의 경계다. NVIDIA의 `bbox`는 `[x, y, width, height]`다.

## 학습과 평가를 나누는 기준

- 원문 단위로 묶고 같은 회사·보고서 계열·정정본은 같은 분할에 둔다. 현재 공개 표 두 문서는 서식을 공유하므로 둘 다 학습 후보로만 둔다. 같은 셀이나 페이지를 무작위로 학습·평가에 섞지 않는다.
- 질문을 모델에 보낼 때 이미지와 질문만 입력한다. 정답, 근거 좌표, 행·열 번호, 출처 메타데이터는 입력에서 뺀다. 동일 질문도 다른 버전의 원문에서는 답이 달라진다.
- OCR은 문자 오류율(문자 편집거리 합 ÷ 정답 문자 수 합), 숫자 완전 일치율과 부호·배율 오류를 기록한다. Vision은 표와 차트 각각 값과 단위가 모두 맞아야 정답으로 센다.
- 표본은 숫자 위주다. 일반 한글 인식 학습에는 제목·머리글·한영 혼합 약어, 괄호 음수, `%p`, 억원·백만원처럼 배율이 다른 자료를 추가한다. DART 원문이나 IR에 없는 수치는 추정해 정답으로 넣지 않는다.

## 검증과 재현

다음 명령은 `ocr_vision` 기준이다. 이미 생성한 데이터는 Python 3와 Pillow만 있으면 오프라인으로 확인할 수 있다. 검증기는 셀 이미지의 픽셀과 표 텍스트, 질문의 정답 연결, 중복 이미지, OCR 결과 집계, 리츠와 합성 표본의 해시를 확인한다.

```bash
python tools/verify.py
```

새 환경에서 공개 원본을 다시 받아 렌더링하려면 아래 명령을 사용한다. 빌드 결과를 덮어쓰지 않도록 새 경로를 지정한다. Python 3.12에서 검증했다. 재현 도구는 이 세 문서의 체크섬·표 양식에 맞춰져 있다.

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r tools/requirements.txt
python tools/build.py --only train --out rebuilt --cache sources
python reits_eval/prepare.py --rebuild rebuilt/reits_eval
python nvidia_ko_train/prepare.py --rebuild rebuilt/nvidia_ko_train
```

`build.py`는 원문 4파일(PDF·HWPX 각 2개)을 먼저 체크섬으로 확인한다. [원문 기록](train/sources.jsonl)에 공개 링크와 해시가 있다. 재사용 시 무료 공개된 버전을 저장한 캐시를 지정해도 된다. `--only train`은 공개 자료만 처리한다.

공개 표는 23~30쪽과 32~33쪽에서 HWPX의 두 줄 머리글과 빈 구분 행을 따로 처리했다. 행별로 PDF 글자를 위치순으로 읽고 XML 셀 문자열과 공백 제거 후 한 글자씩 비교했다. 둘이 다르면 작업을 중단한다. 두 형식은 같은 발행본에서 나온 것이므로 통계 자체의 사실성까지 검증하는 절차는 아니다.

## 팀 내부 리포트 재현

아래 단계는 기존 평가에 쓰인 원본 PDF를 가진 경우에만 실행한다. 공개 데이터 검증에는 필요 없다. 브랜치의 `ocr_vision/private/` 경로는 Git 추적에서 제외했다. 원문을 그 안에 `report.pdf`로 둔다. 기존 수작업 차트 주석 파일이 있다면 `private/labels/`에 `charts.jsonl`과 `qa.jsonl` 두 파일을 둔다.

```bash
python tools/build.py --only van_review --van private/report.pdf --out private
python tools/baseline.py --review private/van_review --out private/baseline
python tools/verify.py --private private
```

PDF만 사용하면 표 4개·셀 201개·표 질문 120개·그림 4개를 다시 만든다. 기존 수작업 차트 13문항도 복원하려면 첫 명령에 `--labels private/labels`를 추가한다. 각 출력 디렉터리는 새로 생성하므로 다시 실행할 때는 다른 빈 경로를 쓴다. 세 명령은 내부 파일을 외부 서비스에 전송하지 않는다.

[인식 기준선](baseline/metrics.json)을 재현하려면 Tesseract 한국어·영어 언어팩이 필요하다. `tesseract`가 PATH에 있어야 한다. 실측 환경은 Ubuntu 24.04, Tesseract 5.3.4, kor·eng 패키지 4.1.0-2, 216dpi, PSM 6이다. 언어팩과 버전에 따라 점수가 달라질 수 있다. 리츠 재생성과 IR 대조에는 Poppler의 `pdftotext`도 필요하다.

```bash
python paired_checks/check.py --ir
```

## 추가 확보 조건

[OpenDART 약관](https://opendart.fss.or.kr/intro/terms.do)을 지키고 인증키는 공유 파일에 넣지 않는다. 공공데이터포털의 [공시 원문](https://www.data.go.kr/data/15060602/openapi.do), [XBRL](https://www.data.go.kr/data/15060624/openapi.do), [전체 재무제표](https://www.data.go.kr/data/15060626/openapi.do)는 이용허락범위 제한 없음으로 표시된다. [공시검색](https://www.data.go.kr/data/3075133/openapi.do)과 기업 IR 등 별도 원자료의 이용조건을 각각 확인한다. 이번 검산에는 공개 HTML과 PDF 텍스트층을 사용했고 인증 API 호출이나 대규모 수집은 하지 않았다.

AI Hub 신청 목적 초안은 다음과 같다.

> 국내 금융·경제 문서의 표와 그래프에서 행·열, 계정명, 회계기간, 금액과 단위를 추출하는 한국어 OCR 및 문서 질의응답 모델을 연구합니다. 원문과 답변의 일치 여부를 검수하고 수치·부호·단위의 오류율을 평가합니다. 승인된 이용자와 저장 환경 안에서만 데이터를 처리하며 원본을 재배포하지 않습니다.
