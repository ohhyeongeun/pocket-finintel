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
