# 1.1 검증 기록 · 2026-12-30 KST

## 위기 전 원·달러 환율 급변

1995~2025년 [FRED DEXKOUS](https://fred.stlouisfed.org/series/DEXKOUS)의 결측 제외 7,773일을 평가했다. 1994년은 초기 이력 확보에만 썼다. 1.0의 early_warning에 매일 그날까지의 22개 관측값만 전달했다. 당일 절대변동률과 직전 20개 절대변동률로 계산한 임계값을 비교했다. 임계값은 1%와 중앙값 + 4 × 1.4826 × MAD 중 큰 값이다.

사건 기준일 전 10개 관측일에 한 번 이상 경보가 울리면 사건 적중이다. 아래 날짜는 사건의 공개 기준점이며 위기 시작일 또는 최초로 알 수 있었던 날을 뜻하지 않는다.

|기준 사건|기준일|사전 경보일|
|---|---|---|
|[한국 IMF 지원 요청](https://www.imf.org/en/news/articles/2015/09/29/18/03/nb9725)|1997-11-21|11-20|
|[리먼브러더스 파산](https://www.federalreservehistory.org/essays/great-recession-and-its-aftermath)|2008-09-15|09-02, 09-08|
|[WHO 팬데믹 발표](https://www.who.int/news-room/speeches/item/who-director-general-s-opening-remarks-at-the-media-briefing-on-covid-19---11-march-2020)|2020-03-11|03-02|
|[SVB 폐쇄](https://www.fdic.gov/about/financial-reports/reports/2023annualreport/ar23section7.pdf)|2023-03-10|없음|

|사전 관측일|포착 사건|구간 안 경보일|구간 밖 경보일|
|---:|---:|---:|---:|
|5|2/4|2|149|
|10 (주 평가)|3/4|4|147|
|20|3/4|7|144|

10일 기준 TP 4, FP 147, FN 36, TN 7,586. 일별 정밀도 2.65%, 재현율 10%, F1 4.19%, 정확도 97.65%. 항상 경보를 끈 기준선 정확도 99.49%보다 낮다. 사건 당일·이후와 다른 위기도 구간 밖으로 분류하므로 147건이 모두 평온한 날의 오작동이라는 뜻은 아니다. 사후 선택한 사건 4개로 일반화할 수 없다. 최신 이력의 관측일 기준이며 당시 실제 배포 시차·수정 이력은 복원하지 못했다. 매매 가능 시점의 예측 성과로 해석하면 안 된다.

## DART와 상충 탐지

[2026-12-29 DART 첫 페이지](https://dart.fss.or.kr/dsac001/mainAll.do?selectDate=2026.12.29)에서 접수번호·회사명·제목·날짜·링크 100건을 수집했다. [일반 공시](https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20261229901125)와 [정정 공시](https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20261229901111)가 포함됐다. 제목 병합으로 93개로 줄던 문제를 접수 URL 기준으로 고쳤다. 목록의 정정 마크 33건과 일반 67건을 제목 규칙이 모두 구분했다. 같은 HTML에 표시된 정정 문구의 인식 검사이며 본문 진위 판단은 아니다.

- 실기사 검토는 12월 29일 연합뉴스 제목 13개에서 가능한 78쌍이다. 주담대와 국고채처럼 지표가 다르거나 동일 방향으로 보도한 경우는 비상충으로 분류했다. 제목 기준 비상충 78쌍 중 오탐 0건. 실제 양성 부재로 정밀도·재현율은 미정이다. 한 매체·하루의 편의 표본이며 쌍끼리 독립적이지 않다. 기사 ID는 validation.py에 있다.
- 별도 [통제 사례](examples/pairs.json)는 같은 날을 가정한 합성 제목 24쌍이다. 같은 대상·지표·기간에 대해 반대로 주장한 12쌍과 시점·대상·전망 차이 등 비상충 12쌍으로 구성했다. 기존 review 방향 판정 TP 8, FP 6, FN 4, TN 6. 정확도 58.33%, 정밀도 57.14%, 재현율 66.67%, F1 61.54%. 자작 예제이며 블라인드 평가가 아니다. 시점·통화쌍 혼동과 사전 밖 표현 누락을 확인했다.

## 재현

저장소 루트에서 실행한다. 기존 두 프로젝트 연동은 README의 PYTHONPATH 설정이 필요하다. 별도로 [Qwen 공식 GGUF](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF)에서 qwen2.5-0.5b-instruct-q4_k_m.gguf를 받아 로컬 경로를 지정한다. 모델과 수집 원문은 저장소에 포함하지 않았다.

```bash
python -m unittest -v
python -m pocket_finintel.validation
python -m pip install '.[local]'
python -m pocket_finintel.desk --dart-date 2026-12-29 --integrate --gguf /path/to/model.gguf
python -m pocket_finintel.validation --gguf /path/to/model.gguf
```

검증 명령은 --fred 옵션으로 FRED 원본 CSV도 받는다. --snapshot은 해당 날짜 기사 13개와 DART 100건이 있는 당시 desk.json을 가진 경우만 쓴다. RSS는 시간이 지나면 내용이 바뀐다. 상황실은 최근 100일만 표시한다. 당시 결과는 evaluation.json에 보관했다.

## CPU 추론

Qwen2.5-0.5B-Instruct Q4_K_M, llama-cpp-python 0.3.38, CPU 4스레드, ChatML, 1,024 토큰 문맥, temperature 0, seed 42. GGUF 직접 실행으로 Ollama 서버는 사용하지 않았다. 분류는 ALERT/NORMAL 두 답만 허용했다. 숫자 비교를 모델에 맡길 수 있는지 확인하기 위해 기존 규칙과 출력을 비교했다.

통합 실행에서 ECB·FRED 둘 다 변동률이 임계값 미만이었으나 모델은 둘 다 ALERT를 출력했다. 한국어 요약은 서로 다른 출처의 수치를 한 범위로 섞었고 160토큰에서 잘렸다. 요약은 검토용 JSON에만 저장한다. 경보·가상지급은 모델 출력에 의존하지 않는다. 원본 피드 총 410건, 가상 결제 5건, 중복 1건 제외, 대사 일치.

40개 관측일을 한꺼번에 요약하는 시도는 문맥 한도를 넘었다. 이력 검증은 각 날짜를 독립적으로 분류하고 자유 요약을 요청하지 않도록 분리했다. 아래 일치율은 기존 비교식 재현 능력이며 금융위기 예측 정확도와 다르다.

40개 관측일 중 4개 일치(10.0%). 규칙 경보와 일치 4, 규칙 정상과 일치 0, 과잉 경보 36, 누락 0. 모델 파일 SHA-256은 evaluation.json의 sha256.q에 기록했다.
