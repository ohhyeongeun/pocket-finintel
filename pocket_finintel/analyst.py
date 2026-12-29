"""Optional local inference, isolated from tools and raw news text."""
import json
from urllib.request import Request, ProxyHandler, build_opener
from .sources import Direct


def summarize(report, model, opener=None):
    facts = [{"source": r["source"], "move": r["move_pct"], "threshold": r["threshold_pct"]}
             for r in report["warnings"]]
    counts = {key: sum(bool(h[key]) for h in report["headlines"])
              for key in ("risks", "flags", "events")}
    prompt = ("주어진 환율 절대변동률과 임계값(%) 및 기사 분류 건수만 한국어로 요약하세요. "
              "추측과 투자 권유 금지. " + json.dumps([facts, counts], ensure_ascii=False))
    payload = dict(model=model, stream=False, prompt=prompt, options=dict(temperature=0))
    req = Request("http://127.0.0.1:11434/api/generate", data=json.dumps(payload).encode(),
                  headers={"Content-Type": "application/json"})
    client = opener or build_opener(ProxyHandler({}), Direct())
    with client.open(req, timeout=90) as response:
        text = json.load(response)["response"]
    if not isinstance(text, str) or not text.strip():
        raise ValueError("empty response")
    return text.strip()
