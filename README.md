# Pocket FinIntel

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
- 실시간 모드에서만 두 공급처에 고정 URL로 요청합니다. API 키가 필요 없습니다. 한 피드가 실패하면 오류와 남은 결과를 출력하고 종료 코드 2를 반환합니다. DB 사용 시 과거 관측값이 남으므로 날짜와 errors를 확인하세요.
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
