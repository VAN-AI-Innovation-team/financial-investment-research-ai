# 한국어·숫자 OCR 학습용 합성 표 샘플

NVIDIA의 한국어 훈련 분할에서 한글과 숫자가 섞인 표 이미지 5장을 골랐다. OCR 입력과 라벨을 읽고 학습 코드에 연결하는 데 쓸 수 있다. 임의로 조합한 문구와 숫자이므로 재무 분석이나 재무 질의응답의 정답으로 쓰지 않는다. 숫자·통화 기호·퍼센트와 소수점이 어떻게 주석 처리되어 있는지 확인할 때 유용하다.

## 구성

- `images/`는 배포된 JPEG 그대로이며 `train.jsonl`은 한 줄에 한 이미지의 전사와 좌표를 담는다. 첫 샤드에서 0부터 세어 5, 9, 39, 65, 69번 레코드를 골랐다. 출처의 `sample_ids`는 각각 8, 16, 54, 77, 95다.
- `image`는 이 폴더 기준 상대 경로다. `text`는 합성 원문이고 `width`와 `height`는 픽셀 단위다. `annotations` 아래에 `word_bboxes` 107개, `line_bboxes` 93개, `para_bboxes` 89개와 `relation_graph`가 있다. 같은 글자를 다른 단위로 표현하므로 세 수치를 더해 학습 건수로 세지 않는다. `word_bboxes` 한 항목이 여러 어절일 수 있다.
- `bbox`는 왼쪽 위를 기준으로 한 픽셀 좌표 `[x, y, 폭, 높이]`다. `quad`에는 네 꼭짓점이 들어 있다. 표의 의미상 행·열 번호나 병합 셀 관계는 제공하지 않는다.
- 사진 배경, 낮은 대비, 장식 글꼴이 포함된다. 숫자 판독 보조용으로 쓰고 실제 재무표 평가는 별도로 실시한다.

## 재현

Python 3와 Pillow로 첫 명령을 실행하면 기록된 해시와 JPEG 디코딩, 치수, 좌표 범위를 점검한다. 둘째 명령은 추가로 h5py와 requests가 필요하다. 버전을 고정한 원본 HDF5의 필요한 구간만 읽어 지정한 빈 폴더에 샘플을 만들고 동일한 해시가 나오는지 검사한다. 서버가 HTTP 부분 응답을 지원해야 한다.

```bash
python prepare.py
python prepare.py --rebuild ../nvidia_ko_train_rebuilt
```

## 출처와 이용 조건

© NVIDIA Corporation, [OCR-Synthetic-Multilingual-v1](https://huggingface.co/datasets/nvidia/OCR-Synthetic-Multilingual-v1), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [한국어 훈련 첫 파일](https://huggingface.co/datasets/nvidia/OCR-Synthetic-Multilingual-v1/blob/69696a1cc543ef3a0f8e9892a89c17293e915263/ko/train/train_000.h5)에서 5장을 선택했다. HDF5의 이미지를 개별 파일로 꺼내고 전사·좌표를 JSONL로 재구성했다. 필드명을 정리하고 출처 인덱스와 무결성 확인용 해시를 추가했다. 원본 픽셀과 좌표는 바꾸지 않았다. 재사용할 때 위 출처, 라이선스와 변경 내용을 함께 표시한다.
