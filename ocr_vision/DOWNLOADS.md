# 금융 문서 OCR·비전 데이터 다운로드

**저장소에 포함된 표본은 바로 사용할 수 있다.** 기업활동조사 표·차트, NVIDIA 한국어 합성 이미지 5장, 리츠 평가 문서 9쪽을 다시 받으려면 아래 원본을 사용한다. [출처별 확보 현황](catalog.csv)과 [실행 및 검증 방법](USAGE.md)도 함께 확인할 수 있다.

## 기업활동조사 원본 4개

동일한 발행본의 PDF와 HWPX를 짝지어야 한다. PDF에는 실제 지면이, HWPX에는 표의 행·열과 셀 값이 들어 있다. 이전 연도 수치는 다음 발행본에서 달라질 수 있다.

| 발행 기관과 자료 | 발표일 | 지면 | 표 원본 |
|---|---|---|---|
| 통계청 [2023년 기업활동조사 결과(잠정)](https://mods.go.kr/board.es?act=view&bid=234&list_no=434236&mid=a10301010000) | 2024-12-18 | [PDF 받기](https://mods.go.kr/boardDownload.es?bid=234&list_no=434236&seq=7) | [HWPX 받기](https://mods.go.kr/boardDownload.es?bid=234&list_no=434236&seq=9) |
| 국가데이터처 [2024년 기업활동조사 결과(잠정)](https://mods.go.kr/board.es?act=view&bid=234&list_no=442417&mid=a10301010000) | 2025-12-16 | [PDF 받기](https://mods.go.kr/boardDownload.es?bid=234&list_no=442417&seq=12) | [HWPX 받기](https://mods.go.kr/boardDownload.es?bid=234&list_no=442417&seq=11) |

[공공누리 제1유형](https://www.kogl.or.kr/info/licenseType1.do)이 적용된다. 재사용할 때 [기관·저작물·가공 내역](train/NOTICE.md)을 함께 표시한다. 파일별 SHA-256과 HWPX의 XML 경로는 [원본 목록](train/sources.jsonl)에 있다.

## 한국어 OCR 학습과 독립 평가

| 자료 | 내려받기 | 접근과 이용 조건 |
|---|---|---|
| NVIDIA [OCR-Synthetic-Multilingual-v1](https://huggingface.co/datasets/nvidia/OCR-Synthetic-Multilingual-v1) | [한국어 훈련 첫 파일](https://huggingface.co/datasets/nvidia/OCR-Synthetic-Multilingual-v1/resolve/69696a1cc543ef3a0f8e9892a89c17293e915263/ko/train/train_000.h5) 전체는 약 10.9GB다. 5장만 필요하면 [부분 다운로드 방법](nvidia_ko_train/README.md)을 쓴다. | © NVIDIA Corporation, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). 합성 숫자를 기업 실적으로 사용하지 않는다. |
| 국토교통부 [리츠 투자보고서](https://www.data.go.kr/data/15134455/fileData.do) | [KDoc-OCRBench-V2 고정 버전](https://huggingface.co/datasets/ONTHEIT/KDoc-OCRBench-V2/tree/e94ba5be6b3c6ec4fed85b0789fc73395f6930fb)과 [9쪽별 다운로드 URL·해시](reits_eval/manifest.csv) | [선별한 PDF 9쪽](reits_eval/licenses.csv)은 이용허락범위 제한 없음. 검사 주석은 © ONTHEIT, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). 이 프로젝트에서는 평가에만 쓴다. |
| [KoOCR-Bench v2](https://huggingface.co/datasets/schift-io/koocr-bench-v2) | 배포 페이지에서 `accounting_table`의 DART 공개 87쪽 확인 | 배포자가 평가 전용으로 지정했다. 학습과 튜닝에서 제외한다. 저장소에 원본은 없다. |

CC BY 4.0 자료를 다시 배포할 때는 출처와 라이선스 링크, 변경 내역을 유지한다.

## AI Hub에서 별도 신청할 자료

아래 4건은 공개 명세만 확인했다. 원본은 저장소에 포함하지 않았다. 각 링크에서 내국인 본인 확인과 이용 목적 등록을 거쳐 신청한다. [AI Hub 이용정책](https://aihub.or.kr/intrcn/guid/usagepolicy.do)에 따라 승인된 범위에서만 사용한다. 미승인자에게 원본을 제공할 수 없으며 국외 반출에는 별도 합의가 필요하다.

| 신청 페이지 | 우선 선별할 범위 | 파일과 용도 |
|---|---|---|
| [표 이미지-텍스트 쌍](https://www.aihub.or.kr/aihubdata/data/view.do?dataSetSn=71709) | 경제 74,301건 | JPG·HTML·JSON으로 병합 셀과 열 머리글 학습 |
| [시각화 자료 질의응답](https://www.aihub.or.kr/aihubdata/data/view.do?dataSetSn=71812) | 재정금융 739문서·11,085쌍 | PDF·PNG·JSON으로 근거와 답 연결 |
| [차트 이미지-텍스트 쌍](https://www.aihub.or.kr/aihubdata/data/view.do?dataSetSn=71706) | 경제 64,334건 | JPG·JSON으로 축·범례·단위 인식 |
| [금융업 특화 문서 OCR](https://www.aihub.or.kr/aihubdata/data/view.do?dataSetSn=632) | 은행·보험 양식 각 25,000장 | JPG·PNG와 JSON 좌표로 인쇄체·필기 검출 |

## 공시 원문과 검산 자료

- **금융감독원 OpenDART** — [공시검색](https://opendart.fss.or.kr/guide/detail.do?apiGrpCd=DS001&apiId=2019001)에서 접수번호를 찾은 뒤 같은 번호의 [공시 원문 XML](https://opendart.fss.or.kr/guide/detail.do?apiGrpCd=DS001&apiId=2019003)과 [재무제표 XBRL](https://opendart.fss.or.kr/guide/detail.do?apiGrpCd=DS003&apiId=2019019)을 요청한다. [전체 재무제표](https://opendart.fss.or.kr/guide/detail.do?apiGrpCd=DS003&apiId=2019020)의 접수번호와 연결·별도, 기간, 단위도 일치해야 한다. API에는 개인 인증키가 필요하다. [이용약관](https://opendart.fss.or.kr/intro/terms.do)을 확인하고 키는 공개하지 않는다.
- **공정거래위원회** — [2025년 공시대상기업집단 주식소유현황 분석·공개](https://www.ftc.go.kr/www/selectBbsNttView.do?key=12&bordCd=3&searchCtgry=01,02&nttSn=46408)의 [본문 PDF](https://www.ftc.go.kr/www/downloadBbsFile.do?atchmnflNo=51521)와 [붙임 ZIP](https://www.ftc.go.kr/www/downloadBbsFile.do?atchmnflNo=51523)에서 지분율 표를 확인할 수 있다. 공공누리 제1유형으로 출처를 표시하고, 가공 전에 인명·연락처와 제3자 자료를 확인한다.
- **기업 사례** — [삼성전자 2024년 4분기 실적발표 6쪽](https://images.samsung.com/kdp/ir/events/2024/2024_4Q_conference_kor.pdf#page=6)과 [삼성전자·웹젠 공시 검산 기록](paired_checks/README.md)에서 단위 환산과 계정 합계를 확인할 수 있다. 기업 IR 원본은 링크만 제공한다. 학습·재배포 시 기업별 이용 조건을 확인한다.
