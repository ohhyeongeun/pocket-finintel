# Pocket FinIntel 2.0

[검증 결과와 한계](V2.md) · [측정값 JSON](v2-results.json) · [1.1 비교 기준](EVALUATION.md)

원·달러 환율과 미국 시장 스트레스 지표를 결합하고 한국어 보도와 DART 정정표를 검토하는 개인용 금융 상황실입니다. 로컬에서 실행하고 결과는 private 폴더에 저장합니다. 주문 기능은 없습니다.

1995~2025년 직전 10개 관측일 기준으로 경보 정밀도는 2.65%에서 4.49%로 바뀌었습니다. 네 기준 사건 중 세 사건을 포착했습니다. 사후 평가이고 정밀도가 낮아 투자 결정에 사용하기에는 부적절합니다.

## 시작하기

Python 3.10 이상에서 다음 명령으로 상황실을 만듭니다. 상황실 기본 실행은 표준 라이브러리만 사용합니다.

```sh
git clone https://github.com/ohhyeongeun/pocket-finintel.git
cd pocket-finintel
python -m pocket_finintel.monitor --count 3 --interval 5
python -m pocket_finintel.desk --amend 20261229801098
```

**private/index.html**에서 복합 경보, 시계열 그래프, 순차 검증, 정정 전후 표와 기사 출처를 확인하세요. **private/desk.json**은 다른 도구에서 읽을 수 있습니다. 파일은 실행마다 갱신됩니다. 출력 폴더는 --out으로 지정합니다. 데이터 수집에 실패하면 가능한 부분을 출력하고 종료 코드 2를 반환합니다. 0건은 수집 오류와 별도로 표시합니다.

- 장중 시세가 필요 없으면 첫 번째 Python 명령은 생략합니다. 별도 터미널에서 `python -m pocket_finintel.monitor --count 0 --interval 30`을 실행하면 종료할 때까지 시세를 갱신합니다. **private/monitor.html**은 자동 갱신되고 상황실 본문은 실행 시점의 요약입니다. 모니터는 원화 비트코인 한 종목만 다룹니다.
- --amend는 정정공시 접수번호를 여러 번 지정할 수 있습니다. 최근 공시 목록은 기본 당일 RSS 또는 --dart-date YYYY-MM-DD로 선택한 최근 100일 이내 첫 페이지입니다. 과거의 개별 정정표는 --amend를 사용하세요.
- --light는 추가 거시 시계열과 정정표 조회를 생략합니다. `python -m pocket_finintel.walk`로 26개 연도별 검증을 재실행합니다. 파일 입력은 --folder 뒤에 DEXKOUS, VIXCLS, BAA10Y, T10Y2Y 네 CSV를 확장자 없이 담은 폴더를 지정합니다.
- 추론은 선택 사항입니다. `python -m pip install '.[local]'` 후 `python -m pocket_finintel.compare /path/model.gguf --full`로 동일한 수치 비교를 실행합니다. --full 생략 시 8개만 평가합니다. 모델 파일은 별도로 준비합니다. Windows에서는 작은따옴표 대신 큰따옴표도 쓸 수 있습니다.

## 퀀트와 통합원장 동시 실행

[검증 기록](VALIDATION.md) · 기존 프로젝트의 Python 모듈을 그대로 호출합니다. 아래 명령은 별도 가상환경에서 실행하세요. 이미 저장소가 있다면 경로만 맞추면 됩니다.

```bash
git clone https://github.com/ohhyeongeun/quant-portfolio-audit.git ../quant-portfolio-audit
git clone https://github.com/ohhyeongeun/unified-ledger-sandbox.git ../unified-ledger-sandbox
python -m pip install numpy
export PYTHONPATH="../quant-portfolio-audit:../unified-ledger-sandbox"
python -m unittest -v
python -m pocket_finintel.desk --integrate
```

Windows PowerShell에서는 export 줄을 다음으로 바꿉니다.

```powershell
$env:PYTHONPATH = "../quant-portfolio-audit;../unified-ledger-sandbox"
```

## 버전별 모듈

| 버전 | 구현과 해석 |
|---|---|
| 0.2 | [수집기](pocket_finintel/feeds.py)에서 ECOS 731Y001 매매기준율(공개 sample, 최근 10일), FRED DEXKOUS, DART 당일 RSS 추가. 고시 기준별 시계열 분리 |
| 0.3 | 연합뉴스 경제·BBC Business·연준 등의 제목을 정책·실적·기업행동·시장으로 분류 |
| 0.4 | [분석기](pocket_finintel/analysis.py)의 ENTITIES 사전을 바탕으로 제목에 함께 나온 기업·국가·산업을 원문과 연결 |
| 0.5 | 직전 20개 절대변동률의 중앙값 + 4 × 1.4826 × MAD와 1% 중 큰 값 이상이면 경보. 관측치 22개 미만, 충돌, 5일 초과 공백은 제외 |
| 0.6 | 지정학·공급망 키워드와 동시 등장 대상의 1단계 이웃을 표시 |
| 0.7 | 동일 날짜·대상·사건 분류에서 반대 방향 표현, 정정 또는 동일 제목을 검토 후보로 표시 |
| 0.8 | [로컬 AI](pocket_finintel/analyst.py)는 --model 뒤에 설치된 Ollama 모델명을 지정할 때만 동작. 127.0.0.1:11434로 변동 지표와 분류 건수만 전달 |
| 0.9 | [연동 모듈](pocket_finintel/bridge.py)은 ECB 환율의 최근 5회 단순수익률 r에 대해 round(10000 × (1+r)) 최소단위의 가상 청구서를 생성하고 마지막 요청 재전송 후 대사 |
| 1.0 | [상황실](pocket_finintel/desk.py)이 이번 수집 표본을 독립 HTML과 JSON으로 출력 |
| 1.1 | [기준 검증](EVALUATION.md)과 DART 접수번호 중복 검사 |
| 1.2–1.3 | [거시 패널](pocket_finintel/markets.py)과 조건부 경보 |
| 1.4 | [로컬 GGUF 비교](pocket_finintel/compare.py) |
| 1.5–1.7 | [한국어 응답 분류](pocket_finintel/korean.py), [정정 전후 표](pocket_finintel/revisions.py), [근거가 있는 사례](examples/korean_claims.json) |
| 1.8 | [연도별 검증](pocket_finintel/walk.py) |
| 1.9 | [장중 모니터](pocket_finintel/monitor.py) |
| 2.0 | [통합 화면](pocket_finintel/platform.py)과 재현용 검증 자료 |

뉴스는 제공처가 반환한 목록 중 UTC 기준 최근 100일 범위입니다. 단순 문자열 탐색은 부정문, 동음이의어, 다른 지표를 놓칠 수 있습니다. 관계망은 계약·납품의 증거가 아니며 상충 후보는 허위 판정이 아닙니다. 네 사건에 대한 사후 검증만 수행했습니다. 피드별 이용 조건을 확인하고 기사 목록 및 개인 자료는 공개 저장소에 올리지 마세요.

## 경량 CLI와 Python API


개인 프로젝트에서 공개 금융 자료를 수집하고, 수치가 서로 맞는지 확인하고, 검토할 사건을 추리는 Python 모듈입니다. Python 3.10 이상에서 실행하며 런타임 의존성은 표준 라이브러리뿐입니다. 정부기관과 무관한 독립 프로젝트입니다.

## 30초 데모

```bash
git clone https://github.com/ohhyeongeun/pocket-finintel.git
cd pocket-finintel
python -m pocket_finintel --csv examples/demo.csv --as-of 2026-01-02
```

가상 자료 DEMO에서는 A의 값이 100에서 105로 변해 **+5%** 경보가 뜹니다. B는 전일 자료가 없어 당일 대조에만 쓰입니다. OTHER는 같은 날 100과 110이 들어와 **conflict**로 표시됩니다. 같은 제목의 기사 두 건은 원문 링크를 모두 보존하고 한 줄로 묶습니다.

## 공개 데이터 실행

```bash
python -m pip install .
finintel --live --age 40
finintel --live --db intel.sqlite --watch USD/KRW --json
finintel --db intel.sqlite --watch FED --age 40
python -m unittest -v
```

- [미 연준 통화정책 RSS](https://www.federalreserve.gov/feeds/feeds.htm)에서 발표 제목과 UTC 기준 날짜, 원문 링크를 가져옵니다. 발표 간격이 길면 기본 5일 범위에 기사가 없을 수 있습니다.
- [ECB 90일 환율 XML](https://www.ecb.europa.eu/stats/policy_and_exchange_rates/euro_reference_exchange_rates/html/index.en.html)에서 같은 날짜의 KRW/EUR 값을 USD/EUR 값으로 나눠 달러당 원화를 계산합니다. 두 피드는 서로 다른 주제를 다룹니다. 환율을 대조하려면 동일 기준시점의 별도 자료를 CSV로 추가하세요.
- 기본 CLI의 실시간 모드에서는 두 공급처에 고정 URL로 요청합니다. API 키가 필요 없습니다. 한 피드가 실패하면 오류와 남은 결과를 출력하고 종료 코드 2를 반환합니다. DB 사용 시 과거 관측값이 남으므로 날짜와 errors를 확인하세요.
- 기본 저장소는 메모리입니다. --db를 지정하면 로컬 SQLite에 평문으로 누적합니다. --watch는 출력 필터이며 반복 지정 가능합니다. 저장할 때는 전체 입력을 반영합니다.

## 다른 프로젝트에서 사용

```python
from datetime import date
from pocket_finintel import brief, render
from pocket_finintel.sources import live

rows = [
    dict(day="2026-01-01", topic="SAMPLE", source="Desk", value=100, url="https://desk.example/1"),
    dict(day="2026-01-02", topic="SAMPLE", source="Desk", value=96, url="https://desk.example/2"),
]
report = brief(rows, as_of=date(2026, 1, 2), move=3, gap=0.5)
print(render(report))
alerts = [s for s in report["signals"] if s["status"] == "move"]
```

기존 CSV, 금융 API, 대시보드의 자료를 위 딕셔너리 형식으로 변환해 brief에 전달합니다. live()는 (rows, errors)를 돌려줍니다. CLI의 --csv는 여러 번 쓸 수 있습니다. [예제](examples/demo.csv)와 같은 UTF-8 헤더를 사용하세요.

| 입력 | 규칙 |
|---|---|
| day | YYYY-MM-DD 관측일. 기준일 이후 입력은 거부 |
| topic | 단위·시각·조정 기준이 동일한 시계열 또는 기사 주제 |
| source | 원제공자 이름을 일관되게 사용 |
| url | 공개 HTTPS 근거 링크. 인증 정보와 비공개 주소 제외 |
| value 또는 title | 양의 유한 가격·환율 또는 기사 제목 중 하나 |

## 판정과 한계

1. 각 시계열의 최신일 관측값에 대해 (최대−최소)/최소 × 100이 --gap(기본 0.5%)을 초과하면 conflict로 표시합니다. 직전일에 충돌이 있으면 prior_conflict입니다.
2. --age(기본 5일)를 초과한 최신값은 stale, 관측 간격 초과는 long_gap, 첫 관측은 baseline입니다. --age는 기사 표시 기간도 조절합니다.
3. 최근 두 관측일에 각각 값이 하나로 정해지는 동일 출처끼리만 비교합니다. 비교 불가 시 unmatched, 절대 변동률이 --move(기본 3%) 이상인 출처가 하나라도 있으면 move, 나머지는 quiet입니다. 기준치는 예시이며 수익 예측이나 매매 신호로 검증되지 않았습니다.
4. 날짜와 주제가 같고 공백·대소문자를 정리한 제목이 같으면 묶습니다. 출처 개수는 독립 보도나 사실 확인을 보장하지 않습니다.
5. 날짜·주제·출처·URL·제목이 같으면 기존 수치를 갱신합니다. --as-of는 관측일 필터이며 정정 전 시점의 데이터 복원을 지원하지 않습니다. 로컬 DB는 개인 소규모 자료용입니다.

## License

[Apache-2.0](LICENSE) · 외부 데이터 이용 및 재배포 조건은 각 제공처에서 확인하세요.
