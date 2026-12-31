"""美国 CPI：东方财富主源 + BLS 备源。"""


from typing import Any

from astock.core.datetime_utils import today_local_date
from astock.datasets.macro.common import macro_record, with_fallback
from astock.datasets.result import FetchResult
from astock.providers._shared.parsing import parse_iso_date, parse_period, to_float
from astock.providers.akshare import economics as ak_econ
from astock.providers import bls

# 2025 年政府停摆期间 BLS 未采集 2025-10 调查数据；财政部按 TIPS 应急条款公布该月
# NSA 指数 325.604。BLS 对缺 2025-10 基期的序列不发布 2026-10 同比，故两处断点按
# 指数静态补算：2025-10 = 325.604 / 2024-10(315.664) - 1，2026-10 = 337.511 / 325.604 - 1。
_MISSING_CPI_INDEX: dict[str, float] = {"2025-10": 325.604}
_CPI_GAP_YOY: dict[str, float] = {
    "2025-10": round((325.604 / 315.664 - 1.0) * 100.0, 4),
    "2026-10": round((337.511 / 325.604 - 1.0) * 100.0, 4),
}


def _fill_known_gaps(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_period = {str(r["period"]): r for r in records}
    for period, value in _CPI_GAP_YOY.items():
        if period not in by_period:
            by_period[period] = macro_record(
                region="us", period=period, metric="cpi_yoy", value=value
            )
    return [by_period[k] for k in sorted(by_period)]


def _normalize_cpi_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    today = today_local_date().isoformat()
    out: list[dict[str, Any]] = []
    for row in rows:
        period = row.get("period")
        value = row.get("cpi_yoy")
        if not period or value is None:
            continue
        release = row.get("cpi_release_date")
        if release and release > today:
            continue
        out.append(
            macro_record(
                region="us",
                period=str(period),
                metric="cpi_yoy",
                value=float(value),
            )
        )
    out.sort(key=lambda r: r["period"])
    return _fill_known_gaps(out)


def fetch_cpi_eastmoney() -> FetchResult:
    df = ak_econ.fetch_usa_cpi_yoy()
    if df is None or df.empty:
        return FetchResult.failure("东方财富 CPI：空结果")

    rows: list[dict[str, Any]] = []
    for _, raw in df.iterrows():
        period = parse_period(raw.get("时间") or raw.get("日期"))
        value = to_float(raw.get("现值"))
        release = parse_iso_date(raw.get("发布日期"))
        if not period:
            continue
        rows.append({"period": period, "cpi_yoy": value, "cpi_release_date": release})
    records = _normalize_cpi_rows(rows)
    if not records:
        return FetchResult.failure("东方财富 CPI：无有效已发布数据")
    return FetchResult(records=records, ok=True)


def _bls_yoy_from_index(points: dict[str, float]) -> list[dict[str, Any]]:
    filled = _MISSING_CPI_INDEX | points
    rows: list[dict[str, Any]] = []
    for period, value in sorted(filled.items()):
        year, month = int(period[:4]), int(period[5:7])
        prev_key = f"{year - 1:04d}-{month:02d}"
        if (prev := filled.get(prev_key)) is None or prev == 0:
            continue
        yoy = (value / prev - 1.0) * 100.0
        rows.append({"period": period, "cpi_yoy": yoy})
    return rows


def fetch_cpi_bls(*, start_year: int = 2008) -> FetchResult:
    end_year = today_local_date().year
    points, errors = bls.fetch_cpi_index_points(start_year=start_year, end_year=end_year)
    rows = _bls_yoy_from_index(points)
    records = _normalize_cpi_rows(rows)
    if not records:
        msg = "; ".join(errors[:3]) if errors else "BLS CPI：无有效数据"
        return FetchResult.failure(msg)
    fr = FetchResult(records=records, ok=True)
    if errors:
        fr.errors.extend(errors)
    return fr


def fetch_cpi() -> FetchResult:
    """CPI：东财主源，失败/空/明显滞后时回退 BLS。"""
    return with_fallback(
        fetch_cpi_eastmoney(),
        fetch_cpi_bls,
        max_lag_months=3,
        label="CPI",
        fallback_error_label="BLS 回退失败",
    )
