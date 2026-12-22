"""Fetch and clean interest rate series from the TCMB EVDS API."""

import pandas as pd
import requests

BASE_URL = "https://evds3.tcmb.gov.tr/igmevdsms-dis/"
SERIES = {
    "Policy rate (monthly)": "TP.BISPOLFAIZ.TUR",
    "Deposit rate (weekly)": "TP.TRY.MT02",
    "Commercial loan rate (weekly)": "TP.KTF17",
}


def parse_series(payload, code, monthly=False):
    """Convert EVDS JSON items into a sorted numeric time series."""
    items = payload.get("items", [])
    if not items:
        raise ValueError(f"No observations returned for {code}.")
    df = pd.DataFrame(items)
    column = code.replace(".", "_")
    if column not in df.columns:
        column = code
    if "Tarih" not in df or column not in df:
        raise ValueError(f"Unexpected response format for {code}.")

    # EVDS uses DD-MM-YYYY for daily/weekly and YYYY-M for monthly data.
    raw_dates = df["Tarih"].astype(str)
    dates = pd.to_datetime(raw_dates, format="%d-%m-%Y", errors="coerce")
    if monthly:
        month_dates = pd.to_datetime(raw_dates, format="%Y-%m", errors="coerce")
        dates = dates.fillna(month_dates).dt.to_period("M").dt.to_timestamp("M")
    values = pd.to_numeric(df[column], errors="coerce")
    result = pd.Series(values.to_numpy(), index=dates, name=code)
    result = result[result.index.notna()].dropna().sort_index()
    result = result[~result.index.duplicated(keep="last")]
    if result.empty:
        raise ValueError(f"No usable numeric observations for {code}.")
    return result


def fetch_rates(api_key, start, end):
    """Request each series at its native frequency to avoid false weekly data."""
    if not api_key.strip():
        raise ValueError("An EVDS API key is required.")
    results = {}
    for name, code in SERIES.items():
        url = (f"{BASE_URL}series={code}&startDate={start:%d-%m-%Y}"
               f"&endDate={end:%d-%m-%Y}&type=json")
        try:
            response = requests.get(url, headers={"key": api_key}, timeout=30)
            response.raise_for_status()
            series = parse_series(response.json(), code, "monthly" in name)
        except requests.RequestException as exc:
            status = exc.response.status_code if exc.response is not None else "network"
            raise ValueError(f"EVDS request failed ({status}) for {code}. Check your key and connection.") from None
        except (KeyError, TypeError, ValueError, AttributeError):
            raise ValueError(f"EVDS returned unusable data for {code}.") from None
        results[name] = series
    return pd.DataFrame(results).sort_index()


def sample_rates():
    """Fixed synthetic values; never present them as TCMB observations."""
    weekly = pd.date_range("2025-01-03", periods=8, freq="W-FRI")
    monthly = pd.to_datetime(["2024-12-31", "2025-01-31"])
    return pd.DataFrame({
        "Policy rate (monthly)": pd.Series([40.0, 38.0], index=monthly),
        "Deposit rate (weekly)": pd.Series([44, 43.5, 43, 43, 42.8, 42.5, 42, 42.5], index=weekly),
        "Commercial loan rate (weekly)": pd.Series([53, 52.6, 52, 51.8, 51.5, 51.1, 51, 50.2], index=weekly),
    }).sort_index()
