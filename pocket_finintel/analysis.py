"""Explainable headline screening. Terms indicate mentions only."""
from itertools import combinations

EVENTS = {"통화정책": ("금리", "rate cut", "interest rate", "fomc", "monetary policy"),
          "실적": ("영업이익", "실적", "earnings", "profit"),
          "기업행동": ("merger", "acquisition", "인수합병", "증자", "배당"),
          "시장": ("증시", "환율", "shares", "stocks", "dollar")}


def match(title, rules):
    return {k: [w for w in words if w.casefold() in title.casefold()]
            for k, words in rules.items() if any(w.casefold() in title.casefold() for w in words)}


def classify(headlines):
    for h in headlines:
        h["events"] = match(h["title"], EVENTS)

ENTITIES = {"기업/삼성전자": ("삼성전자", "samsung electronics"),
            "기업/SK하이닉스": ("하이닉스", "sk hynix"),
            "기업/테슬라": ("tesla", "테슬라"), "기업/엔비디아": ("nvidia", "엔비디아"),
            "국가/한국": ("한국", "south korea"), "국가/중국": ("중국", "china", "chinese"),
            "국가/미국": ("미국", "united states"), "국가/일본": ("일본", "japan"),
            "산업/반도체": ("반도체", "chip", "semiconductor", "hbm"),
            "산업/금융": ("은행", "bank", "보험"), "산업/에너지": ("원유", "oil", "gas", "석유"),
            "산업/자동차": ("전기차", "자동차", "electric car")}


def graph(headlines, rules=ENTITIES):
    edges = {}
    for h in headlines:
        h["entities"] = sorted(match(h["title"], rules))
        for pair in combinations(h["entities"], 2):
            edges.setdefault(pair, set()).update(r["url"] for r in h["evidence"])
    return [dict(nodes=list(pair), urls=sorted(urls)) for pair, urls in edges.items()]


def early_warning(rows, as_of):
    """Compare last session with preceding twenty daily absolute moves."""
    from statistics import median
    from datetime import date
    result = []
    for key in sorted({(r["topic"], r["source"]) for r in rows if r.get("value")}):
        prices = {}
        for r in rows:
            if (r["topic"], r["source"]) == key and r.get("value") and r["day"] <= as_of:
                prices.setdefault(r["day"], set()).add(float(r["value"]))
        days = sorted(prices)[-22:]
        if len(days) < 22 or any(len(prices[d]) != 1 for d in days):
            continue
        dates = [date.fromisoformat(d) for d in days] + [date.fromisoformat(as_of)]
        if any((b-a).days > 5 for a, b in zip(dates, dates[1:])):
            continue
        p = [next(iter(prices[d])) for d in days]
        moves = [abs(b/a-1)*100 for a, b in zip(p, p[1:])]
        center = median(moves[:-1])
        mad = median(abs(v-center) for v in moves[:-1])
        threshold = max(1., center + 4*1.4826*mad)
        result.append(dict(topic=key[0], source=key[1], day=days[-1], move_pct=moves[-1],
                           threshold_pct=threshold, alert=moves[-1] >= threshold))
    return result

RISK = {"지정학": ("sanctions", "tariff", "conflict", "war ", "관세", "제재", "전쟁", "분쟁"),
        "공급망": ("shipping", "shortage", "supply chain", "공급망", "물류", "수출통제", "운송")}


def exposures(headlines, edges):
    for h in headlines:
        h["risks"] = match(h["title"], RISK)
        h["related"] = sorted({n for e in edges if set(e["nodes"]) & set(h["entities"])
                              for n in e["nodes"]} - set(h["entities"])) if h["risks"] else []


def review(headlines):
    """Surface conflicting directional claims for human review."""
    groups = {}
    for i, h in enumerate(headlines):
        h["flags"] = []
        if match(h["title"], {"check": ("정정", "오보", "사실무근", "가짜뉴스", "correction", "false claim") }):
            h["flags"].append("정정·부인 표현")
        if h["sources"] > 1:
            h["flags"].append("동일 제목 재전송 가능")
        direction = match(h["title"], {"up": ("상승", "인상", "증가", "rises", "raises"),
                                       "down": ("하락", "인하", "감소", "falls", "cuts")})
        if len(direction) == 1:
            for entity in h["entities"]:
                for event in h["events"]:
                    key = (h["day"], entity, event)
                    groups.setdefault(key, {}).setdefault(next(iter(direction)), []).append(i)
    for key, sides in groups.items():
        if len(sides) == 2:
            for i in sides["up"] + sides["down"]:
                headlines[i]["flags"].append("방향 상충 후보 · " + " / ".join(key))
