# VAN 금융 문서 OCR·비전 학습 데이터 조사

김수용 · 2026년 12월 21일 · 공개 연구 자료

**기존 문서에서 학습용 데이터를 만들 수 있다.** 국내 기업활동조사 2개 연도에서 PDF와 HWPX를 대조해 중복을 뺀 OCR 이미지·정답 2,489쌍을 만들었다. 같은 자료로 표를 읽는 질문 2,520개와 차트 질문 48개도 준비했다. 실제 금융 문서 판독은 VAN 리포트와 리츠 투자보고서로 따로 점검한다.

**다음 확보 1순위는 한글과 영문 약어가 섞인 표 머리글, 부호와 단위가 붙은 수치다.** VAN 리포트를 기존 OCR로 읽었을 때 머리글은 24개 중 11개만 맞았다. 숫자 셀에서 발생한 오류 4건은 모두 퍼센트포인트의 `%p`를 `%0`으로 읽은 경우였다. 이를 보강하려면 [AI Hub 경제 표](https://www.aihub.or.kr/aihubdata/data/view.do?dataSetSn=71709)를 우선 신청하고, 팀 리포트의 다른 서식도 확보하는 편이 좋다.

[원본 다운로드 및 신청 링크](DOWNLOADS.md) · [공개 출처 14건과 확보 상태](catalog.csv) · [데이터 사용법과 재현](USAGE.md) · [공시 검산 기록](paired_checks/README.md)

## 바로 시작하기

[브랜치 ZIP 받기](https://github.com/ksyint/financial-investment-research-ai/archive/refs/heads/sub_kimsooyong.zip) · [브라우저용 조사 보고서](조사결과.html)

저장소 루트에서 아래 명령으로 포함된 표본을 오프라인 검증할 수 있다. Python과 Pillow가 필요하다. HTML 보고서는 브랜치 ZIP을 풀어 브라우저로 열면 예시와 부록을 함께 볼 수 있다.

```bash
cd ocr_vision
python tools/verify.py
```

공개 데이터마다 이용 조건이 다르다. [기업활동조사 출처](train/NOTICE.md), [NVIDIA 출처](nvidia_ko_train/README.md), [국토교통부·ONTHEIT 출처](reits_eval/README.md)를 재사용할 때 함께 유지한다. 저장소의 코드 라이선스와 데이터별 권한은 별개다.

## 지금 사용할 수 있는 데이터

| 구분 | 실제 확보량 | 무엇을 확인할 수 있나 |
|---|---:|---|
| [공개 표 OCR](train/ocr_unique.jsonl) | 2,489쌍 | 숫자 2,385개와 업종명 104개. 셀 이미지에서 문자열 읽기 |
| [표 구조](train/tables.jsonl)와 [표 질문](train/qa.jsonl) | 20쪽·2,520문항 | 업종과 연도를 찾아 값·증감률·단위 구분 |
| [차트 질문](train/chart_qa.jsonl) | 2쪽·48문항 | 추이 그래프와 산업별 막대에서 수치·단위 읽기 |
| [한국어 합성 OCR](nvidia_ko_train/README.md) | 5장·93행 | 배경과 글꼴이 다른 한글·숫자 혼합 예시 |
| [리츠 외부 평가](reits_eval/README.md) | 9쪽·747개 검사 | 표 관계 689개, 문장 54개, 머리말·꼬리말 4개. 표에서 18문항도 선별 |

두 이미지는 같은 자료에서 잘라낸 OCR 학습 예시다. 전사에는 표에 있는 기호를 유지하고 단위는 별도 필드에 둔다.

| [제조업 매출액](train/pages/survey2024_p27.png) | [제조업 매출액 증감률](train/pages/survey2024_p27.png) |
|---|---|
| ![매출액 셀](train/crops/survey2024_p27_r02_c8.png) | ![증감률 셀](train/crops/survey2024_p27_r02_c9.png) |
| `1,972.7` 조원 | `5.7` % |

표 OCR과 표 질문은 같은 셀을 사용한다. 리츠 18문항도 기존 검사에 포함된 셀에서 만들었다. 행 수나 질문 수를 독립 문서 수로 더하면 실제 규모가 과장된다. **공개 통계 2종은 같은 계열의 서식이며, 잘라낸 OCR 정답에 등장하는 문자는 총 64종이다.** 첫 실험과 오류 분석에 적합하지만 한국어 금융 문서 전반을 학습하기에는 부족하다.

## 같은 숫자를 읽어도 단위와 발행본이 중요하다

[통계청 2023년판](https://mods.go.kr/board.es?act=view&bid=234&list_no=434236&mid=a10301010000)과 [국가데이터처 2024년판](https://mods.go.kr/board.es?act=view&bid=234&list_no=442417&mid=a10301010000)에서 각각 통계표 10쪽과 인포그래픽 1쪽을 골랐다. 두 PDF 표지의 [공공누리 제1유형](https://www.kogl.or.kr/info/licenseType1.do) 표시를 확인했다. [출처 및 가공 내역](train/NOTICE.md)을 함께 보존한다.

| 실제 입력 | 확인한 정답 | 주의할 점 |
|---|---|---|
| [2024년판 27쪽](train/pages/survey2024_p27.png) 제조업의 2024년 매출액 | 1,972.7조원 | 같은 행 오른쪽의 5.7은 증감률(%)이다. |
| [같은 판 5쪽](train/pages/survey2024_p05.png) 산업별 그래프의 제조업 매출액 | 1,973조원 | 그래프가 반올림해 표시한 숫자를 정답으로 쓴다. |
| [2023년판 27쪽](train/pages/survey2023_p27.png)과 2024년판 27쪽의 2023년 전체 매출액(금융보험업 제외) | 각각 3,203.5조원과 3,203.8조원 | 같은 질문에 발행본별로 답이 달라지는 경우가 112개다. 문서 ID와 발행일을 유지한다. |
| [리츠 투자보고서 제11기](reits_eval/pdfs/국토교통부_리츠정보_투자보고서1%2041.pdf) 당기누적 당기순이익(손실) | (480,644,705)원 | 괄호는 음수 표시다. 최근 3개월 열과 누적 열을 구분한다. |

## VAN 리포트에서 확인한 OCR 오류

팀 내부 리포트 한 건의 표에서 셀 위치를 먼저 제공하고 Tesseract 5.3.4의 한국어·영어 인식기로 각 셀을 읽었다. 공백을 제거하고 한글을 NFC로 정규화했다. 부호·소수점·대소문자·단위는 그대로 채점했다.

| 대상 | 완전 일치 | 일치율 | 문자 오류율 |
|---|---:|---:|---:|
| 전체 | 151 / 201 | 75.1% | 9.5% |
| 숫자·기호 | 119 / 123 | 96.7% | 0.7% |
| 열 머리글 | 11 / 24 | 45.8% | 29.6% |
| 나머지 셀 | 21 / 54 | 38.9% | 12.9% |

일반 % 셀은 28개 모두 맞았고 %p 셀은 28개 중 24개를 맞혔다. [OCR 집계](baseline/metrics.json)만 공개한다. 원문 PDF, 페이지와 셀 이미지, 질문별 정답 및 OCR 개별 예측은 제외했다. 원문을 보유한 팀원은 [로컬 재현 절차](USAGE.md)로 다시 생성할 수 있다.

이는 한 문서에서 위치를 알고 잘라낸 셀의 **문자 인식** 결과다. 표 탐지, 행·열 연결, 차트 이해, 투자 수익률은 측정하지 않았다. 이번 작업에서는 모델을 새로 학습하지 않았다.

## 추가 확보 순서

| 순위 | 자료와 공식 규모 | 활용과 제약 |
|---|---|---|
| 1 | AI Hub [표 이미지-텍스트 쌍](https://www.aihub.or.kr/aihubdata/data/view.do?dataSetSn=71709) 중 경제 74,301건 | JPG와 HTML로 표 구조를 학습하고 JSON에서 병합표와 헤더를 선별한다. 문자별 좌표는 별도 작업이 필요하다. |
| 2 | AI Hub [시각화 자료 질의응답](https://www.aihub.or.kr/aihubdata/data/view.do?dataSetSn=71812) 중 재정금융 739문서·11,085쌍 | 문서와 시각 요소를 연결한다. 생성 모델이 만든 답은 단위·기간부터 검수한다. |
| 3 | AI Hub [차트 이미지-텍스트 쌍](https://www.aihub.or.kr/aihubdata/data/view.do?dataSetSn=71706) 중 경제 64,334건 | 축과 범례, 증감 방향을 읽는 데 쓴다. 주식 차트 전용 자료는 아니다. |
| 보조 | AI Hub [금융업 특화 문서 OCR](https://www.aihub.or.kr/aihubdata/data/view.do?dataSetSn=632) 50,000장 | 은행·보험 양식의 필기·인쇄체 검출용이다. 기업 분석표와 서식이 다르다. |
| 병행 | [NVIDIA 한국어 합성 OCR](https://huggingface.co/datasets/nvidia/OCR-Synthetic-Multilingual-v1) 훈련 1,814,994장 | CC BY 4.0. 5장만 받았다. 금액과 문구는 합성이므로 재무 사실로 사용하지 않는다. |

AI Hub 4건은 공개 명세를 확인한 신청 후보이며 원본을 신청하거나 받지 않았다. [이용정책](https://aihub.or.kr/intrcn/guid/usagepolicy.do)에 따라 신청자 본인 확인과 목적 명시가 필요하다. 승인받지 않은 팀원에게 원본을 공유하거나 별도 합의 없이 국외로 반출하지 않는다. [DART 회계표 평가셋 87쪽](https://huggingface.co/datasets/schift-io/koocr-bench-v2)은 제작자가 평가 전용으로 지정해 학습과 튜닝에서 제외한다.

## 기존 코드와 공시를 연결하는 방법

현재 매매 엔진은 [RuleStrategy](../strategies/RuleStrategy.py)에서 가격·수급 등 지표를 만들고 [규칙 평가기](../orchestrator/rules.py)로 사용자가 지정한 조합을 평가한다. 이 브랜치의 문서 자료는 매매 엔진과 분리돼 있다. 문서에서 추출한 수치를 새 지표로 쓰려면 종목과 공시 시점, 단위를 먼저 검증하고 과거 데이터에서 효과를 따로 평가해야 한다.

- **코드 저장소** — [VAN main](https://github.com/VAN-AI-Innovation-team/financial-investment-research-ai/tree/774215ead400f3883b7cd22bedafb6bd485ee53f)의 PNG 13개는 대시보드 화면이다. [재무 ETL](https://github.com/VAN-AI-Innovation-team/financial-investment-research-ai/blob/774215ead400f3883b7cd22bedafb6bd485ee53f/etl/fundamental.py)은 PER·PBR·배당수익률을 처리한다. 다른 두 공개 브랜치에서도 문서·전사 쌍을 확인하지 못했다. [Jev](https://github.com/browser-use/jev-ultrafast)는 페이지 요소를 골라 조작하는 브라우저 에이전트라 학습 데이터 목록에서 제외했다.
- **공시 원문** — 텍스트층이 있으면 먼저 직접 추출하고, 이미지로만 존재하는 부분에 OCR을 적용한다. 리츠 9쪽 중 6쪽은 텍스트가 추출됐고 3쪽은 추출되지 않았다. [삼성전자와 웹젠 검산](paired_checks/README.md)에서는 DART 표의 값 7개와 삼성전자 IR의 값 3개를 대조했다. 삼성전자 매출액의 표 단위는 백만원이지만 기본주당이익은 원이다. 웹젠은 게임매출액과 기타수익을 합쳐야 영업수익이 된다.
- **시점 관리** — [공시검색](https://opendart.fss.or.kr/guide/detail.do?apiGrpCd=DS001&apiId=2019001)에서 정정 이력과 접수번호를 남기고 같은 접수번호의 [문서 원본](https://opendart.fss.or.kr/guide/detail.do?apiGrpCd=DS001&apiId=2019003)과 [XBRL](https://opendart.fss.or.kr/guide/detail.do?apiGrpCd=DS003&apiId=2019019)을 대조한다. [전체 재무제표](https://opendart.fss.or.kr/guide/detail.do?apiGrpCd=DS003&apiId=2019020)의 연결·별도, 당기·누적, 통화·배율을 구분한다. 공개 시각이 없으면 다음 거래일부터 사용하는 보수적 기준을 제안한다. 후발 정정값은 과거 시점에 소급하지 않는다.

## 후속 실험 제안

1. 경제 표와 재정금융 질의응답 두 자료를 우선 신청할지, 승인받을 팀원과 저장 환경을 정한다.
2. 추가로 확보할 리포트는 같은 버전의 PDF·HTML·표 원본·차트 작성용 CSV를 묶어 관리한다.
3. 새 문서의 회사와 양식을 기준으로 학습·검증·평가를 나눈다. 같은 원문, 정정본, 잘라낸 셀을 한 그룹으로 둔다. 리츠 18문항은 값과 단위가 함께 맞은 비율을 기록하고, 텍스트 미추출 6문항은 따로 보고한다.
