"""美国 CPI：主源缺月时用 BLS 指数同比补齐（含 2025-10 TIPS 指数基期）。"""

import pytest

from astock.datasets.macro import us_cpi
from astock.datasets.result import FetchResult


def _eastmoney_with_oct_gaps() -> FetchResult:
    return FetchResult(
        records=[
            {"region": "us", "period": "2025-09", "metric": "cpi_yoy", "value": 3.0},
            {"region": "us", "period": "2025-11", "metric": "cpi_yoy", "value": 2.7},
            {"region": "us", "period": "2026-09", "metric": "cpi_yoy", "value": 3.7},
            {"region": "us", "period": "2026-11", "metric": "cpi_yoy", "value": 3.7},
        ]
    )


def _bls_index_points() -> tuple[dict[str, float], list[str]]:
    # BLS 缺 2025-10 指数（2025 年停摆未采集），需由 TIPS 指数常量补基期。
    return (
        {
            "2024-10": 315.664,
            "2025-09": 324.8,
            "2025-11": 324.122,
            "2026-09": 336.94,
            "2026-10": 337.511,
            "2026-11": 336.04,
        },
        [],
    )


def test_cpi_fills_missing_months_from_bls_index(monkeypatch):
    monkeypatch.setattr(us_cpi, "fetch_cpi_eastmoney", _eastmoney_with_oct_gaps)
    monkeypatch.setattr(us_cpi.bls, "fetch_cpi_index_points", lambda **_: _bls_index_points())

    by_period = {r["period"]: r["value"] for r in us_cpi.fetch_cpi().records}

    assert sorted(by_period) == [
        "2025-09",
        "2025-10",
        "2025-11",
        "2026-09",
        "2026-10",
        "2026-11",
    ]
    assert by_period["2025-10"] == pytest.approx(round((325.604 / 315.664 - 1) * 100, 4))
    assert by_period["2026-10"] == pytest.approx(round((337.511 / 325.604 - 1) * 100, 4))
    assert by_period["2026-09"] == 3.7


def test_cpi_skips_bls_when_primary_has_no_gaps(monkeypatch):
    monkeypatch.setattr(
        us_cpi,
        "fetch_cpi_eastmoney",
        lambda: FetchResult(
            records=[
                {"region": "us", "period": "2026-10", "metric": "cpi_yoy", "value": 3.7},
                {"region": "us", "period": "2026-11", "metric": "cpi_yoy", "value": 3.7},
            ]
        ),
    )

    def fail_bls() -> FetchResult:
        raise AssertionError("无断点不应调用 BLS")

    monkeypatch.setattr(us_cpi, "fetch_cpi_bls", fail_bls)
    assert len(us_cpi.fetch_cpi().records) == 2
