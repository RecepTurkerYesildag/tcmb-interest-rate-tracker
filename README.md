# TCMB Interest Rate Tracker

A Python and Streamlit dashboard that retrieves Turkish interest rates directly
from the Central Bank of the Republic of Türkiye (TCMB) EVDS API, calculates
period-over-period changes and optionally summarizes them with Gemini.

## Features

- Live EVDS API connection using your own API key.
- Native-frequency charts and latest available observation dates.
- Weekly changes in deposit and commercial loan rates in basis points.
- Monthly changes in the policy rate (BIS compilation via EVDS).
- Optional Gemini-generated summary; deterministic summary without an AI key.
- CSV export and a clearly labelled synthetic sample mode.

## Run locally

Requires Python 3.10 or newer.

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Enter your EVDS API key in the sidebar and click **Fetch live data**.
Alternatively, copy `.env.example` to `.env` and add your own credentials.
The Gemini key is optional; select **Generate AI summary** explicitly to make
an AI API call. Model availability and API charges depend on your account.

### API keys

- EVDS: sign into [EVDS](https://evds3.tcmb.gov.tr/), open your profile and
  copy the API key. See the [official Python guide](https://evds3.tcmb.gov.tr/igmevdsms-dis/documents/showDocument?docId=4).
- Gemini: obtain your own key at [Google AI Studio](https://aistudio.google.com/apikey).
  The model ID can be changed in the sidebar or environment file.

Never commit real keys. `.env` is ignored by Git. Keys are sent in the respective
API request headers, not in URLs or exported data.

## Data series

| Series | EVDS code | Frequency |
|---|---|---|
| Policy rate (BIS compilation) | TP.BISPOLFAIZ.TUR | Monthly |
| TRY deposit rate, up to 3 months | TP.TRY.MT02 | Weekly, flow, weighted average |
| TRY commercial loan rate | TP.KTF17 | Weekly, flow, weighted average |

The policy rate is the latest monthly observation, not necessarily today's
announced policy rate. No weekly policy-rate values are invented. Each series
is retrieved separately at its native frequency and missing periods are not
filled. Monthly periods are displayed at calendar month-end in charts.

### Calculation

Change in basis points = (current rate in percent − prior rate in percent) × 100.
For example, 42.00% to 42.50% is +50 bp. A change is calculated only when
observations are in consecutive native-frequency periods.

Python performs all calculations. Gemini receives only the public rate facts
and generates a short narrative; the result must be checked against the table.

## Validation

```bash
python -m unittest -v
```

Tests use synthetic fixtures and mocked HTTP responses. Live EVDS/Gemini access
requires valid user keys and internet connectivity. No investment predictions
or recommendations are provided.

## Project files

- `app.py` — interactive dashboard
- `fetch_data.py` — EVDS requests and data cleaning
- `summary.py` — change calculation and Gemini integration
- `test_tracker.py` — offline tests
