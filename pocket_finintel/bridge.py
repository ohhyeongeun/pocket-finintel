"""Optional integration with quant-portfolio-audit and unified-ledger-sandbox."""
from datetime import date
from math import isclose, isfinite


def replay(rows, as_of):
    from quant_portfolio_audit import simple_returns, performance_metrics
    from ledger_bridge import Bridge
    prices = {}
    for r in rows:
        if r["topic"] == "USD/KRW" and r["source"] == "ECB" and r["day"] <= as_of:
            value = float(r["value"])
            if not isfinite(value) or value <= 0 or prices.setdefault(r["day"], value) != value:
                raise ValueError("invalid or conflicting ECB price")
    days = sorted(prices)
    if len(days) < 22:
        raise ValueError("need at least 22 ECB observations")
    dates = [date.fromisoformat(d) for d in days + [as_of]]
    if any((b-a).days > 5 for a, b in zip(dates, dates[1:])):
        raise ValueError("stale or gapped ECB series")
    returns = simple_returns([[prices[d]] for d in days])[:, 0]
    metrics = performance_metrics(returns)
    total = float(metrics.total_return)
    if not isclose(total, prices[days[-1]]/prices[days[0]]-1, abs_tol=1e-10):
        raise ArithmeticError("return mismatch")
    # Indexed hypothetical invoices. Only a new in-memory sandbox receives them.
    invoices = [dict(id="FX"+day, recipient="exporter", minor=round(10000*(1+float(ret))))
                for day, ret in zip(days[-5:], returns[-5:])]
    bridge = Bridge()
    for event in invoices:
        if bridge.submit(event)["status"] != "settled":
            raise RuntimeError("sandbox refused invoice")
    duplicate = bridge.submit(invoices[-1])
    ledger = bridge.report()
    if not (duplicate["duplicate"] and ledger["reconciled"] and ledger["settled"] == 5
            and ledger["LUMA_minor"] == sum(e["minor"] for e in invoices)):
        raise ArithmeticError("ledger mismatch")
    return dict(start=days[0], end=days[-1], observations=len(days), total_return=total,
                max_drawdown=float(metrics.max_drawdown), annual_volatility=float(metrics.annual_volatility),
                invoices=invoices, duplicate_ignored=True, sandbox=ledger)
