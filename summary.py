"""Calculate changes in Python and optionally summarize them with Gemini."""

import re
import pandas as pd
import requests


def latest_changes(data):
    """Use actual consecutive months/weeks, without filling missing values."""
    rows = []
    for name in data.columns:
        series = data[name].dropna().sort_index()
        if series.empty:
            continue
        latest_date = series.index[-1]
        change = None
        monthly = "monthly" in name
        if len(series) >= 2:
            prior_date = series.index[-2]
            period = "M" if monthly else "W-FRI"
            if (latest_date.to_period(period).ordinal -
                    prior_date.to_period(period).ordinal == 1):
                change = round((series.iloc[-1] - series.iloc[-2]) * 100, 2)
        rows.append({
            "Series": name,
            "Period": latest_date.strftime("%Y-%m" if monthly else "%Y-%m-%d"),
            "Rate (%)": float(series.iloc[-1]),
            "Change (bp)": change,
        })
    return pd.DataFrame(rows)


def rate_summary(changes):
    """Deterministic fallback based on the calculated values."""
    sentences = []
    for _, row in changes.iterrows():
        change = row["Change (bp)"]
        if pd.isna(change):
            movement = "change unavailable (missing prior period)"
        elif change == 0:
            movement = "unchanged from the previous period"
        else:
            direction = "up" if change > 0 else "down"
            movement = f"{direction} {abs(change):g} basis points"
        sentences.append(f"{row['Series']}: {row['Rate (%)']:.2f}% "
                         f"({row['Period']}), {movement}.")
    return " ".join(sentences)


def gemini_summary(facts, api_key, model):
    """Send only public rate facts, never the EVDS key, to Gemini."""
    if not api_key.strip() or not re.fullmatch(r"[A-Za-z0-9._-]+", model):
        raise ValueError("Enter a valid Gemini key and model ID.")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    prompt = ("Summarize the following financial statistics in at most 3 short English "
              "sentences. Use only the supplied facts. Distinguish weekly bank rates "
              "from monthly policy rates. Do not infer missing data, causes, forecasts "
              "or investment advice.\n" + facts)
    try:
        response = requests.post(
            url, headers={"x-goog-api-key": api_key},
            json={"contents": [{"parts": [{"text": prompt}]}]},
            timeout=30,
        )
        response.raise_for_status()
        parts = response.json()["candidates"][0]["content"]["parts"]
        result = " ".join(part.get("text", "") for part in parts
                          if not part.get("thought")).strip()
        if not result:
            raise ValueError("Empty AI response.")
        return result
    except (requests.RequestException, KeyError, IndexError, TypeError, ValueError):
        raise ValueError("Gemini could not generate a summary. Check the key, model and quota.") from None
