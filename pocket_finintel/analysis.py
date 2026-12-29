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
