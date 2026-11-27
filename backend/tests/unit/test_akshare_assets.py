"""美股日线与外盘期货走 akshare 当前接口。"""

import pandas as pd

_BARS = pd.DataFrame(
    {
        "date": ["2026-11-25"],
        "open": [1.0],
        "high": [2.0],
        "low": [0.5],
        "close": [1.5],
        "volume": [10.0],
    }
)


def test_us_daily_calls_hist_sina(monkeypatch):
    import astock.providers.akshare.assets as assets

    calls: list[tuple[str, str, str]] = []

    def hist(symbol: str, period: str, adjust: str) -> pd.DataFrame:
        calls.append((symbol, period, adjust))
        return _BARS.copy()

    monkeypatch.setattr(assets.ak, "stock_us_hist_sina", hist, raising=False)
    out = assets.fetch_us_stock_daily("ANT")
    assert calls == [("ANT", "daily", "qfq")]
    assert out.iloc[0]["close"] == 1.5


def test_us_daily_qfq_readonly_retries_unadjusted(monkeypatch):
    import astock.providers.akshare.assets as assets

    adjusts: list[str] = []

    def hist(symbol: str, period: str, adjust: str) -> pd.DataFrame:
        adjusts.append(adjust)
        if adjust == "qfq":
            raise ValueError("assignment destination is read-only")
        return _BARS.copy()

    monkeypatch.setattr(assets.ak, "stock_us_hist_sina", hist, raising=False)
    out = assets.fetch_us_stock_daily("ANT")
    assert adjusts == ["qfq", ""]
    assert len(out) == 1


def test_commodity_calls_foreign_hist_sina(monkeypatch):
    import astock.providers.akshare.assets as assets

    seen: list[str] = []

    def hist(symbol: str) -> pd.DataFrame:
        seen.append(symbol)
        return _BARS.copy()

    monkeypatch.setattr(assets.ak, "futures_foreign_hist_sina", hist, raising=False)
    assets.fetch_commodity_history("GC")
    assert seen == ["GC"]
