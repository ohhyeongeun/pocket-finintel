# 1.0 연동 검증 · 2026-12-30 KST

Python 3.12 환경에서 두 저장소의 아래 커밋에서 필요한 Python 소스를 가져와 PYTHONPATH에 추가하고 README의 --integrate 명령을 실행했다.

- [quant-portfolio-audit](https://github.com/ohhyeongeun/quant-portfolio-audit/tree/122b15129416b8b0d5f86fe2e1a3d3e59860c503) · simple_returns, performance_metrics
- [unified-ledger-sandbox](https://github.com/ohhyeongeun/unified-ledger-sandbox/tree/d06d5310619ca2c6bc6bc6f33d6a578b553bd1b5) · ledger_bridge.Bridge 및 unified_ledger

## 관측 결과

UTC 2026-12-29 실행 표본 310건. ECB 63, FRED 66, ECOS 6, Fed 8, 연합뉴스 120, BBC 47, DART 0. 제목 병합 후 173건, 동시 등장 관계 5개, 지정학·공급망 후보 6건. FRED는 사전 조회 때 HTTP 503을 반환했으며 최종 실행에는 응답했다. DART는 빈 RSS를 반환하여 공시 항목 파싱은 합성 XML로 검사했다. 로컬 모델이 없어 Ollama 요청과 응답은 모의 테스트만 수행했다.

ECB 달러당 원화 2026-10-01~12-29, 단순수익률 62개. 누적 변동 −2.2036485%, 최대 낙폭 −3.5954363%, 연율 변동성 7.8069543%. 누적 변동은 끝값/시작값 − 1과 math.isclose로 대조했다. 이는 환율 자체의 변화다.

| 가상 청구일 | LUMA 최소단위 |
|---|---:|
| 12-22 | 10042 |
| 12-23 | 9999 |
| 12-24 | 9971 |
| 12-28 | 10035 |
| 12-29 | 9939 |

결제 5건, 중복 1건 제외, 거절 0건. 송금 합계 49,986와 수취 합계 74,077 NIMB 최소단위로 reconciled=true. 환율은 청구액 산출에만 사용했다. 가상 통화 교환은 원장 자체 규칙을 따른다. 매번 메모리 DB를 만들며 외부 자금 이동과 기존 장부 변경은 없다.

실시간 원본은 배포하지 않는다. 재실행 날짜와 공급처 정정에 따라 결과가 바뀐다. 단위 테스트는 고정 예제를 사용한다. 두 외부 모듈이 없으면 연동 테스트를 건너뛴다.
