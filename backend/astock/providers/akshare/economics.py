"""akshare 宏观/债券/汇率原始查询。"""


import akshare as ak
import pandas as pd

from astock.providers._shared.retry import safe_retry_df


def fetch_china_cpi() -> pd.DataFrame | None:
    return safe_retry_df("macro_china_cpi", ak.macro_china_cpi)


def fetch_china_ppi() -> pd.DataFrame | None:
    return safe_retry_df("macro_china_ppi", ak.macro_china_ppi)


def fetch_china_pmi() -> pd.DataFrame | None:
    return safe_retry_df("macro_china_pmi", ak.macro_china_pmi)


def fetch_china_consumer_confidence() -> pd.DataFrame | None:
    return safe_retry_df(
        "macro_china_consumer_confidence",
        ak.macro_china_consumer_confidence,
    )


def fetch_usa_cpi_yoy() -> pd.DataFrame | None:
    return safe_retry_df("macro_usa_cpi_yoy", ak.macro_usa_cpi_yoy)


def fetch_bond_zh_us_rate() -> pd.DataFrame | None:
    return safe_retry_df("bond_zh_us_yield_em", ak.bond_zh_us_yield_em)


def fetch_boc_forex(
    symbol: str,
    *,
    start_date: str,
    end_date: str,
) -> pd.DataFrame | None:
    return safe_retry_df(
        f"fx_boc_rate_sina:{symbol}",
        lambda: ak.fx_boc_rate_sina(
            symbol=symbol,
            start_date=start_date,
            end_date=end_date,
        ),
    )
