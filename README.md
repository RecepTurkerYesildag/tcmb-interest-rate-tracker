# TCMB Interest Rate Tracker

Pulls the policy, deposit and commercial loan rates from the Central Bank of Türkiye
(EVDS) and shows how they moved, in basis points.

## Why I built this

After working around treasury and investment desks, I wanted these three rates on
one page without collecting them by hand.

## Run it

```bash
pip install -r requirements.txt
streamlit run app.py
```

Enter your [EVDS](https://evds3.tcmb.gov.tr/) API key in the sidebar, or copy
`.env.example` to `.env`. There is also a sample mode with made-up data.

A [Gemini key](https://aistudio.google.com/apikey) is optional and only adds a short
written summary. The calculations are done in Python.

## Series

| Rate | EVDS code | Frequency |
| --- | --- | --- |
| Policy rate (BIS compilation) | TP.BISPOLFAIZ.TUR | Monthly |
| TRY deposit, up to 3 months | TP.TRY.MT02 | Weekly |
| TRY commercial loan | TP.KTF17 | Weekly |

The policy rate is the latest monthly value, which may lag the latest decision.
A change is shown only between consecutive periods; gaps are not filled.

Tests run offline: `python -m unittest -v`
