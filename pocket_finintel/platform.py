"""Compose optional modules without turning a stale print into a live alert."""
from datetime import date
from html import escape
import json
from .markets import panel, regime
from .revisions import amendment
from .walk import evaluate


def enrich(report, receipts, monitor, folder=None):
    report["revisions"] = []
    today = date.fromisoformat(report["as_of"])
    try:
        points = [regime(p) for p in panel(folder, report["as_of"])]
        latest = points[-1]
        lag = (today-date.fromisoformat(latest["day"])).days
        report["macro"] = dict(recent=points[-60:], lag=lag,
                               state="지연" if lag > 5 else "점검" if latest["confirmed"]
                               else "환율 단독 급변" if latest["alert"] else "경보 없음")
        historic = [p for p in points if p["day"] < "2026-01-01"]
        if (historic and historic[0]["day"] <= "1995-01-10"
                and historic[-1]["day"] >= "2025-12-20"):
            report["performance"] = evaluate(historic)
    except Exception as exc:
        report["errors"].append("macro · "+type(exc).__name__)
    for receipt in dict.fromkeys(receipts):
        try:
            report["revisions"].append(amendment(receipt))
        except Exception as exc:
            report["errors"].append(f"DART {receipt} · {type(exc).__name__}")
    if monitor.is_file():
        try:
            tick = json.loads(monitor.read_text(encoding="utf8"))[-1]
            report["tick"] = dict(time=str(tick["time"]), price=float(tick["price"]))
        except Exception as exc:
            report["errors"].append("monitor · "+type(exc).__name__)


def spark(values):
    lo, hi = min(values), max(values)
    scale = hi-lo or 1
    points = " ".join(f"{i*180/max(1,len(values)-1):.1f},{38-34*(v-lo)/scale:.1f}"
                      for i, v in enumerate(values))
    return ('<svg viewBox="0 0 180 42" aria-hidden="true"><polyline fill="none" '
            f'stroke="#12827c" stroke-width="1.8" points="{points}"/></svg>')


def cards(report):
    out = []
    if "macro" in report:
        m = report["macro"]
        series = m["recent"]
        p = series[-1]
        status = escape(m["state"])
        out.append(f'<h2>시장 점검 · {status}</h2><small>최근 {len(series)}개 관측일 · '
                   f'환율 기준 {m["lag"]}일 전 · 지표별 세로축 독립</small><section>')
        for k, label in (("fixing", "달러당 원"), ("VIXCLS", "VIX"),
                         ("BAA10Y", "Baa 스프레드 (%p)"), ("T10Y2Y", "10년−2년 (%p)")):
            stamp = escape(p["observed"].get(k, p["day"]))
            graph = spark([x[k] for x in series])
            out.append(f'<article>{label}<h2>{p[k]:,.2f}</h2>{graph}<small>{stamp}</small></article>')
        reason = escape(", ".join(p["reasons"]) or "없음")
        out.append(f'</section><article>환율 절대변동 {p["move_pct"]:.2f}% · 기준 {p["threshold_pct"]:.2f}%'
                   f'<br>추가 스트레스 조건 · {reason}</article>')
    if "performance" in report:
        v = report["performance"]["forward"]
        out.append('<details><summary>2000–2025년 연도별 순차 검증</summary>')
        for k, name in (("alert","환율 단독"), ("confirmed","복합 조건")):
            s = v[k]["metrics"]
            precision = "산출 불가" if s["precision"] is None else f'{s["precision"]:.2%}'
            out.append(f'<p>{name} · 정밀도 {precision} · 사전 구간 밖 경보 {s["fp"]}일</p>')
        out.append('<div style="overflow:auto"><table><caption>연도별 경보 일수</caption>'
                   '<thead><tr><th>연도</th><th>관측일</th><th>환율</th><th>복합</th>'
                   '<th>복합 적중</th><th>사건 전 구간</th></tr></thead><tbody>')
        for fold in report["performance"]["folds"]:
            out.append("<tr>" + "".join(f"<td>{escape(str(fold.get(k, '–')))}</td>"
                       for k in ("year", "n", "fx_only", "alarms", "hits", "observed")) + "</tr>")
        out.append("</tbody></table></div>")
        out.append('<small>사건 전 10개 관측일 기준입니다. 실제 발표 시차와 수정 이력은 반영하지 않았습니다.</small></details>')
    if "tick" in report:
        t = report["tick"]
        out.append(f'<article><a href="monitor.html">장중 기록 열기 ↗</a> · KRW-BTC '
                   f'{t["price"]:,.0f}원 · 저장 시각 {escape(t["time"])}</article>')
    if report.get("revisions"):
        out.append("<h2>정정공시 전후 비교</h2>")
    for rev in report.get("revisions", []):
        out.append(f'<details><summary>{escape(rev["receipt"])} · 변경 {len(rev["rows"])}항목</summary>'
                   f'<a rel="noreferrer" href="{escape(rev["url"])}">DART 원문</a>')
        for row in rev["rows"]:
            diff = "" if row["delta"] is None else f' · 수치 차이 {row["delta"]:+,}'
            out.append(f'<article><b>{escape(row["field"])}{diff}</b>'
                       f'<p>전　{escape(row["before"])}</p>후　{escape(row["after"])}</article>')
        out.append("</details>")
    return "".join(out)
