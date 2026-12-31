"""Generate an offline situation report from a single collection run."""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path
from html import escape
from . import brief
from .feeds import collect
from .analysis import classify, exposures, graph, review, early_warning
from .bridge import replay
from .analyst import summarize, local_gguf
from .dart import filings
from .korean import annotate
from .platform import cards, enrich


def build(rows, counts, today, integrate=False, model=None, gguf=None):
    report = brief(rows, as_of=today, age=100)
    report["feeds"] = counts
    report["errors"] = [k for k, v in counts.items() if not isinstance(v, int)]
    news = report["headlines"]
    classify(news)
    annotate(news)
    report["edges"] = graph(news)
    exposures(news, report["edges"])
    review(news)
    report["warnings"] = early_warning(rows, today.isoformat())
    for key, enabled, fn in [("integration", integrate, lambda: replay(rows, today.isoformat())),
                             ("gguf", gguf, lambda: local_gguf(report, gguf)),
                             ("analyst", model, lambda: summarize(report, model))]:
        if enabled:
            try:
                report[key] = fn()
            except Exception as exc:
                report["errors"].append(f"{key} · {type(exc).__name__}")
    return report


def html(report):
    def e(x):
        return escape(str(x))

    def pct(x):
        return f"{x*100:.3f}%"

    news = report["headlines"]
    alerts = report["warnings"]
    out = ["""<!doctype html><html lang="ko"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>Pocket FinIntel · 금융 상황실</title>
<style>
body{background:#f1f5f8;color:#163048;max-width:1040px;margin:auto;padding:4vw;font:16px/1.65 system-ui}
header{background:#10334c;color:white;padding:24px;border-radius:18px}
h1,h2,p{margin:6px 0} h2{font-size:19px;margin-top:24px}
article,details{background:white;border-radius:12px;padding:14px 18px;margin:8px 0}
section{display:grid;grid-template-columns:repeat(auto-fit,minmax(155px,1fr));gap:8px}
b,a{color:#096c68} strong{color:#ad411e} small{color:#506a78}
summary{cursor:pointer;font-weight:bold}a{overflow-wrap:anywhere}
table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums;text-align:right}
th,td{padding:6px 10px;white-space:nowrap;border-bottom:1px solid #d2e1e8}
caption{text-align:left;font-weight:bold;padding:12px 0}thead,tbody tr:hover{background:#eef7f6}
svg{display:block;width:100%;margin:12px 0}article{overflow-wrap:anywhere}
article h2{margin:4px 0;font-size:26px;font-variant-numeric:tabular-nums}
section article{min-width:0}summary:focus-visible{outline:3px solid #12827c}
@media(max-width:550px){section{grid-template-columns:repeat(2,minmax(0,1fr))}article{padding:12px}}
</style><header>POCKET FININTEL / 2.0<h1>금융 정보 상황실</h1>""",
           e(report["as_of"]) + " UTC · 최근 100일 이내 수집 표본</header>"]
    for err in report["errors"]:
        out.append(f"<strong>확인 필요 · {e(err)}</strong><br>")
    out.append(cards(report))
    out.append("<h2>수집 상태</h2><section>")
    for k, v in report["feeds"].items():
        label = (f"{v}건" if v else "자료 없음") if isinstance(v, int) else v
        out.append(f"<article>{e(k)}<br><b>{e(label)}</b></article>")
    out.append("</section><h2>환율 변동 점검</h2>")
    for s in report["signals"]:
        w = next((x for x in alerts if x["topic"] == s["topic"]), None)
        state = "표본 부족 또는 시차" if not w else (
            ("<strong>점검</strong>" if w["alert"] else "기준 이내") +
            f' · 절대변동 {w["move_pct"]:.2f}% / 임계 {w["threshold_pct"]:.2f}%')
        out.append(f'<article>{e(s["day"])} · {e(s["topic"])} <b>{s["evidence"][0]["value"]:,.2f}</b> 원 · {state}</article>')
    if "integration" in report:
        q = report["integration"]
        l = q["sandbox"]
        out.append(f"""<h2>ECB 환율 분석과 가상 결제</h2><article>{q['start']} ~ {q['end']} · {q['observations']}개 관측
        <p>누적 변동 {pct(q['total_return'])}　최대 낙폭 {pct(q['max_drawdown'])}　연율 변동성 {pct(q['annual_volatility'])}</p>
        <b>대사 일치</b> · {l['settled']}건 결제 · 중복 1건 제외 · {l['LUMA_minor']} LUMA 최소단위 → {l['NIMB_minor']} NIMB 최소단위</article>""")
    if "gguf" in report:
        out.append("<h2>로컬 모델 · 규칙 일치 검사</h2>")
        for r in report["gguf"]["checks"]:
            out.append(f'<article>{e(r["source"])} · 모델 {e(r["predicted"])} / 기준 {e(r["expected"])}</article>')
        out.append("<small>검증 전 AI 초안은 desk.json에만 저장합니다. 경보 계산에 사용하지 않습니다.</small>")
    if "analyst" in report:
        out.append("<h2>로컬 AI 초안 · 검토 필요</h2><article>"+e(report["analyst"])+"</article>")
    out.append("<h2>제목에 함께 등장한 대상</h2>")
    for edge in report["edges"]:
        out.append("<details><summary>"+e(" × ".join(edge["nodes"]))+f' · 근거 {len(edge["urls"])}건</summary>'+
                   " ".join(f'<a rel="noreferrer" href="{e(url)}">원문 {i}</a>' for i, url in enumerate(edge["urls"], 1))+"</details>")
    out.append("<h2>사건과 검토 후보</h2>제목 기반 분류입니다. 상충 여부와 실제 거래 관계는 원문에서 확인하세요.")
    for title, group in [("정정·상충·중복", [h for h in news if h["flags"]]),
                         ("지정학·공급망", [h for h in news if h["risks"]]), ("전체 기사", news)]:
        out.append(f"<details><summary>{title} · {len(group)}건</summary>")
        for h in group:
            tags = [*h["events"], *h["risks"], *h["entities"], *h["flags"]]
            if h.get("stance") in ("denied", "pending", "supported"):
                tags.append({"denied":"부인 후보", "pending":"미확정 후보", "supported":"결정 후보"}[h["stance"]])
            if h["related"]:
                tags.append("연관 후보 " + ", ".join(h["related"]))
            links = " ".join(f'<a rel="noreferrer" href="{e(r["url"])}">{e(r["source"])}</a>' for r in h["evidence"])
            out.append(f'<p>{e(h["day"])} · {e(h["title"])} {links}<br><small>{e(" · ".join(tags))}</small></p>')
        out.append("</details>")
    return "".join(out)+"</html>"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--integrate", action="store_true")
    parser.add_argument("--model")
    parser.add_argument("--gguf", type=Path)
    parser.add_argument("--dart-date")
    parser.add_argument("--out", type=Path, default=Path("private"))
    parser.add_argument("--amend", action="append", default=[], help="DART receipt")
    parser.add_argument("--macro-folder", help="folder containing four FRED CSVs named by series ID")
    parser.add_argument("--light", action="store_true", help="skip macro and DART revision enrichment")
    args = parser.parse_args()
    if args.light and (args.amend or args.macro_folder):
        parser.error("--light excludes --amend and --macro-folder")
    today = datetime.now(timezone.utc).date()
    if args.dart_date:
        from datetime import date
        try:
            delta = (today - date.fromisoformat(args.dart_date)).days
        except ValueError:
            parser.error("--dart-date requires YYYY-MM-DD")
        if not 0 <= delta <= 100:
            parser.error("--dart-date must be within the last 100 UTC days")
    rows, counts = collect(today)
    if args.dart_date:
        rows = [r for r in rows if r["source"] != "DART"]
        try:
            batch = filings(args.dart_date)
            rows.extend(batch)
            counts["DART"] = len(batch)
        except Exception as exc:
            counts["DART"] = type(exc).__name__
    report = build(rows, counts, today, args.integrate, args.model, args.gguf)
    if not args.light:
        enrich(report, args.amend, args.out/"monitor.json", args.macro_folder)
    args.out.mkdir(parents=True, exist_ok=True)
    (args.out/"desk.json").write_text(json.dumps(report, ensure_ascii=False, allow_nan=False, indent=2), encoding="utf8")
    (args.out/"index.html").write_text(html(report), encoding="utf8")
    print(args.out/"index.html", report["feeds"], report["errors"])
    return 2 if report["errors"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
