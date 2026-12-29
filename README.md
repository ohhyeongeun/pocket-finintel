# Pocket FinIntel 1.1

[실제 모델·위기 백테스트·공시·상충 검증](EVALUATION.md) · [측정 JSON](evaluation.json)

기본 경보는 환율의 급변을 표시합니다. 사전 경보 정밀도는 2.65%로 낮았습니다. 모델 출력은 신호나 결제를 변경하지 않습니다.
금융 뉴스와 환율을 한 화면에서 검토하고, 환율 수익률을 기존 퀀트 엔진과 가상 원장으로 재현합니다. 원본 기사와 실행 결과는 GitHub에 자동 전송하지 않습니다.

## 상황실 실행

Python 3.10 이상에서 저장소 루트로 이동해 실행하세요.

```sh
python -m pocket_finintel.desk
```

**private/index.html**을 브라우저로 열면 환율 변동, 제목 동시 등장 관계, 정정·상충 후보, 공급망 기사와 원문 링크를 볼 수 있습니다. **private/desk.json**은 앱 연동용입니다. 매번 새로 수집하며 두 파일을 덮어씁니다. 별도 경로는 --out으로 지정하세요. 자동 새로고침은 없습니다. 수집 실패 또는 선택 모듈 오류 시 부분 결과와 종료 코드 2를 반환합니다. 0건은 조회 범위 내 자료가 없다는 뜻입니다.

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

뉴스는 제공처가 반환한 목록 중 UTC 기준 최근 100일 범위입니다. 단순 문자열 탐색은 부정문, 동음이의어, 다른 지표를 놓칠 수 있습니다. 관계망은 계약·납품의 증거가 아니며 상충 후보는 허위 판정이 아닙니다. 변동 경보의 위기 예측력은 검증하지 않았습니다. 피드별 이용 조건을 확인하고 기사 목록 및 개인 자료는 공개 저장소에 올리지 마세요.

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
