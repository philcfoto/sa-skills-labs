"""
Lab P6 (financial-markets API use case): value a small multi-currency portfolio in GBP.

Shows the data-integration traps that matter in fintech/retail-banking demos:
  * London prices are quoted in pence (GBX), not pounds
  * FX rates must share a base and a timestamp with the prices
  * use Decimal for money; round only at presentation

Mock (default):  quotes + FX from the local mock API
Live (optional): FX from Frankfurter (ECB reference rates, no key):
                 https://api.frankfurter.dev/v2/rates?base=GBP
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

try:
    from .api_client import LabApiClient
except ImportError:
    from api_client import LabApiClient

PORTFOLIO = {"VOD.L": 1200, "HSBA.L": 150, "AAPL": 20, "MSFT": 8}


def value_in_gbp(quotes: list[dict], fx_from_gbp: dict[str, float], holdings: dict[str, int]) -> dict:
    rows, total = [], Decimal("0")
    for q in quotes:
        qty = Decimal(holdings[q["symbol"]])
        price = Decimal(str(q["price"]))
        ccy = q["currency"]
        if ccy == "GBX":                    # pence → pounds
            price_gbp = price / Decimal(100)
        elif ccy == "GBP":
            price_gbp = price
        else:                               # rates are "1 GBP = x CCY"
            price_gbp = price / Decimal(str(fx_from_gbp[ccy]))
        value = qty * price_gbp
        total += value
        rows.append({"symbol": q["symbol"], "qty": int(qty), "ccy": ccy,
                     "price_gbp": price_gbp.quantize(Decimal("0.0001")),
                     "value_gbp": value.quantize(Decimal("0.01"), ROUND_HALF_UP)})
    return {"positions": rows, "total_gbp": total.quantize(Decimal("0.01"), ROUND_HALF_UP)}


def run(client: LabApiClient | None = None) -> dict:
    c = client or LabApiClient()
    quotes = c.request("GET", "/v1/markets/quotes", params={"symbols": ",".join(PORTFOLIO)}).json()["quotes"]
    fx = c.request("GET", "/v1/fx/latest", params={"base": "GBP"}).json()["rates"]
    return value_in_gbp(quotes, fx, PORTFOLIO)


if __name__ == "__main__":
    res = run()
    for p in res["positions"]:
        print(f"{p['symbol']:<7} {p['qty']:>6} × £{p['price_gbp']:>10}  = £{p['value_gbp']:>10}")
    print(f"{'TOTAL':<7} {'':>27}  £{res['total_gbp']:>10}")
