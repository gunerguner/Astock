"""美国 CPI：2025-10 / 2026-10 同比缺失时按已知指数静态补齐。"""

from datetime import date

import pandas as pd
import pytest

from astock.datasets.macro import us_cpi


def test_cpi_fills_oct_gaps_without_bls(monkeypatch):
    monkeypatch.setattr(us_cpi, "today_local_date", lambda: date(2026, 12, 31))
    monkeypatch.setattr(
        "astock.datasets.macro.common.today_local_date", lambda: date(2026, 12, 31)
    )
    monkeypatch.setattr(
        us_cpi.ak_econ,
        "fetch_usa_cpi_yoy",
        lambda: pd.DataFrame(
            [
                {"时间": "2025-09-01", "发布日期": "2025-10-24", "现值": 3.0},
                {"时间": "2025-11-01", "发布日期": "2025-12-18", "现值": 2.7},
                {"时间": "2026-09-01", "发布日期": "2026-10-14", "现值": 3.7},
                {"时间": "2026-10-01", "发布日期": "2026-11-10", "现值": None},
                {"时间": "2026-11-01", "发布日期": "2026-12-10", "现值": 3.7},
            ]
        ),
    )

    def fail_bls() -> None:
        raise AssertionError("补断点不应依赖 BLS 网络")

    monkeypatch.setattr(us_cpi, "fetch_cpi_bls", fail_bls)

    by_period = {r["period"]: r["value"] for r in us_cpi.fetch_cpi().records}

    assert sorted(by_period) == [
        "2025-09",
        "2025-10",
        "2025-11",
        "2026-09",
        "2026-10",
        "2026-11",
    ]
    assert by_period["2025-10"] == pytest.approx(3.1489)
    assert by_period["2026-10"] == pytest.approx(3.6569)
    assert by_period["2026-11"] == 3.7


def test_bls_index_derives_oct_yoy_from_tips_base(monkeypatch):
    monkeypatch.setattr(
        us_cpi.bls,
        "fetch_cpi_index_points",
        lambda **_: ({"2024-10": 315.664, "2026-10": 337.511}, []),
    )

    by_period = {r["period"]: r["value"] for r in us_cpi.fetch_cpi_bls().records}

    assert by_period["2025-10"] == pytest.approx(3.1489)
    assert by_period["2026-10"] == pytest.approx(3.6569)
