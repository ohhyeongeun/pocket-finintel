"""Optional local inference, isolated from tools and raw news text."""
import json
from urllib.request import Request, ProxyHandler, build_opener
from .sources import Direct


def briefing_prompt(report):
    facts = [{"source": r["source"], "move": r["move_pct"], "threshold": r["threshold_pct"]}
             for r in report["warnings"]]
    counts = {key: sum(bool(h[key]) for h in report["headlines"])
              for key in ("risks", "flags", "events")}
    prompt = ("주어진 환율 절대변동률과 임계값(%) 및 기사 분류 건수만 한국어로 요약하세요. "
              "추측과 투자 권유 금지. " + json.dumps([facts, counts], ensure_ascii=False))
    return prompt


def summarize(report, model, opener=None):
    prompt = briefing_prompt(report)
    payload = dict(model=model, stream=False, prompt=prompt, options=dict(temperature=0))
    req = Request("http://127.0.0.1:11434/api/generate", data=json.dumps(payload).encode(),
                  headers={"Content-Type": "application/json"})
    client = opener or build_opener(ProxyHandler({}), Direct())
    with client.open(req, timeout=90) as response:
        text = json.load(response)["response"]
    if not isinstance(text, str) or not text.strip():
        raise ValueError("empty response")
    return text.strip()


def local_gguf(report, path, draft=True):
    """Run local classification. Only validated tags reach the rendered report."""
    from llama_cpp import Llama, LlamaGrammar
    model = Llama(model_path=str(path), n_ctx=1024, n_threads=4, verbose=False,
                  chat_format="chatml", seed=42)
    grammar = LlamaGrammar.from_string('root ::= "ALERT" | "NORMAL"', verbose=False)
    results = []
    for w in report["warnings"]:
        prompt = ("If move is greater than or equal to threshold, output ALERT. "
                  "Otherwise output NORMAL. "
                  f"move={w['move_pct']:.6f}, threshold={w['threshold_pct']:.6f}")
        answer = model.create_chat_completion(messages=[dict(role="user", content=prompt)],
                                               grammar=grammar, temperature=0, max_tokens=12)
        tag = answer["choices"][0]["message"]["content"].strip()
        expected = "ALERT" if w["alert"] else "NORMAL"
        results.append(dict(source=w["source"], predicted=tag, expected=expected,
                            agreement=tag == expected))
    if not results:
        raise ValueError("no eligible signals")
    if not draft:
        return dict(checks=results)
    draft = model.create_chat_completion(messages=[dict(role="user", content=briefing_prompt(report))],
                                         temperature=0, max_tokens=160)
    return dict(checks=results, draft=draft["choices"][0]["message"]["content"],
                finish=draft["choices"][0]["finish_reason"])
