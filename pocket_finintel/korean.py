"""Small, transparent Korean claim-response model. Claims must be scoped."""
from collections import Counter
from math import log
import re

# Original seed sentences, distinct from annotated news cases.
SEEDS = {
    "denied": ["인수설을 전면 부인했다", "협상은 사실무근이라고 밝혔다", "추진한 적 없다",
               "해당 보도는 사실이 아니다", "제안한 바 없다", "거래를 검토한 적이 없다"],
    "pending": ["구체적으로 정해진 바 없다", "현재 방안을 검토 중이다", "확정된 사항이 없다",
                "양측이 협의 중이다", "결정된 바 없다", "인수 여부는 미정이다"],
    "supported": ["계약 체결을 공시했다", "이사회가 발행을 의결했다", "거래를 완료했다",
                  "최종 결정을 발표했다", "합병 계약을 체결했다", "증자를 결정했다"]
}


def grams(text):
    text = re.sub(r"\s+", "", text)
    return [text[i:i+n] for n in (2, 3) for i in range(len(text)-n+1)]


COUNTS = {k: Counter(g for s in sentences for g in grams(s)) for k, sentences in SEEDS.items()}
VOCAB = set().union(*COUNTS.values())


def stance(text):
    features = [g for g in grams(text) if g in VOCAB]
    if len(features) < 2:
        return "unknown"
    scores = {k: sum(log((freq[g]+1)/(freq.total()+len(VOCAB))) for g in features)
              for k, freq in COUNTS.items()}
    return max(scores, key=scores.get)


def infer(claim, response, anchors):
    """Classify a positive claim and its reply, given subject and deal anchors."""
    if not anchors or not all(a and a in claim and a in response for a in anchors):
        return "unknown"
    return stance(response)


def annotate(headlines):
    for h in headlines:
        if any(t in h["title"] for t in ("인수", "매각", "합병", "증자", "계약", "지분")):
            h["stance"] = stance(h["title"])


def evaluate_replies(cases):
    from .validation import metrics
    results = []
    for label, anchors, claim, reply, url in cases:
        prediction = infer(claim, reply, anchors)
        results.append(dict(label=label, predicted=prediction, source=url))
    return dict(correct=sum(r["label"] == r["predicted"] for r in results),
                total=len(results), cases=results,
                denial=metrics((r["label"] == "denied", r["predicted"] == "denied")
                               for r in results))
