import os
from datetime import date, timedelta

import streamlit as st
import pandas as pd
from dotenv import load_dotenv

from fetch_data import SERIES, fetch_rates, sample_rates
from summary import latest_changes, rate_summary, gemini_summary

load_dotenv()
st.set_page_config(page_title="TCMB Interest Rate Tracker", layout="wide")
st.title("TCMB Interest Rate Tracker")
st.caption("Central Bank of the Republic of Türkiye · Interest rate monitoring")

with st.sidebar:
    st.header("Data settings")
    mode = st.radio("Data source", ["Live EVDS API", "Sample data"])
    if mode == "Live EVDS API":
        evds_key = st.text_input("EVDS API key", os.getenv("EVDS_API_KEY", ""), type="password")
        end = st.date_input("End date", date.today(), max_value=date.today())
        start = st.date_input("Start date", end - timedelta(days=365), max_value=end)
        if st.button("Fetch live data", type="primary"):
            st.session_state.pop("live_rates", None)
            st.session_state.pop("live_range", None)
            st.session_state.pop("ai_result", None)
            if start >= end:
                st.error("Choose a start date before the end date.")
            else:
                with st.spinner("Fetching EVDS series..."):
                    try:
                        st.session_state["live_rates"] = fetch_rates(evds_key, start, end)
                        st.session_state["live_range"] = (start, end)
                    except ValueError as exc:
                        st.error(str(exc))
    st.divider()
    st.header("AI settings")
    gemini_key = st.text_input("Gemini API key (optional)",
                               os.getenv("GEMINI_API_KEY", ""), type="password")
    model = st.text_input("Gemini model", os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"))

if mode == "Live EVDS API":
    data = st.session_state.get("live_rates")
    if data is None:
        st.info("Enter your EVDS API key and select Fetch live data to begin.")
        st.stop()
    saved_start, saved_end = st.session_state["live_range"]
    st.caption(f"Source: EVDS · Requested period: {saved_start} to {saved_end}")
    if (start, end) != (saved_start, saved_end):
        st.warning("Dates changed. Fetch live data again to apply them.")
else:
    data = sample_rates()
    st.warning("Sample mode: synthetic data for demonstration only, not real TCMB rates.")

changes = latest_changes(data)
st.subheader("Latest available observations")
columns = st.columns(3)
for col, (_, row) in zip(columns, changes.iterrows()):
    delta = row["Change (bp)"]
    delta_text = f"{delta:+g} bp" if pd.notna(delta) else None
    col.metric(row["Series"], f"{row['Rate (%)']:.2f}%", delta_text,
               delta_color="off")
    col.caption(f"Observation: {row['Period']}")

st.subheader("Interest rate trends")
st.caption("Policy rate: monthly BIS series via EVDS. Bank rates: weekly weighted averages.")
st.line_chart(data[[n for n in SERIES if "weekly" in n]].dropna(how="all"),
              y_label="Annual rate (%)")
st.line_chart(data[["Policy rate (monthly)"]].dropna(), y_label="Policy rate (%)")

st.subheader("Weekly bank rate summary")
facts = rate_summary(changes)
st.write(facts)
st.caption("Bank changes compare consecutive weeks; policy changes compare consecutive months. "
           "100 basis points = 1 percentage point. Missing periods are not filled.")

if gemini_key:
    if st.button("Generate AI summary"):
        st.session_state.pop("ai_result", None)
        try:
            with st.spinner("Generating summary..."):
                st.session_state["ai_result"] = (facts, mode, gemini_summary(facts, gemini_key, model))
        except ValueError as exc:
            st.error(str(exc))
    saved_ai = st.session_state.get("ai_result")
    if saved_ai and saved_ai[:2] == (facts, mode):
        st.markdown("**Gemini-generated summary**")
        st.write(saved_ai[2])
        st.caption("AI interpretation: verify against the figures above.")
else:
    st.caption("Add an optional Gemini API key to generate an AI summary.")

with st.expander("Data table and series codes"):
    st.dataframe(data, width="stretch")
    st.write(SERIES)
st.download_button("Download rates (CSV)", data.to_csv(index_label="Date"),
                   "interest_rates.csv", "text/csv")
st.markdown("[EVDS data source](https://evds3.tcmb.gov.tr/)")
