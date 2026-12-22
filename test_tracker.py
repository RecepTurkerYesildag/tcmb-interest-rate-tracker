import unittest
from datetime import date
from unittest.mock import patch

import pandas as pd
from fetch_data import fetch_rates, parse_series, sample_rates, SERIES
from summary import latest_changes, rate_summary, gemini_summary


class TrackerTests(unittest.TestCase):
    def test_monthly_dates(self):
        s = parse_series({"items": [{"Tarih": "2025-1", "TP_BISPOLFAIZ_TUR": "38"}]},
                         "TP.BISPOLFAIZ.TUR", monthly=True)
        self.assertEqual(s.index[0], pd.Timestamp("2025-01-31"))
        self.assertEqual(s.iloc[0], 38)

    def test_weekly_changes(self):
        stats = latest_changes(sample_rates())
        self.assertEqual(stats["Change (bp)"].tolist(), [-200, 50, -80])
        self.assertIn("down 80 basis points", rate_summary(stats))

    def test_missing_observation(self):
        data = pd.DataFrame({"Deposit rate (weekly)": [30, 31]},
                            index=pd.to_datetime(["2025-01-03", "2025-01-17"]))
        self.assertIsNone(latest_changes(data).iloc[0]["Change (bp)"])

    def test_missing_payload(self):
        with self.assertRaises(ValueError):
            parse_series({"items": []}, "TP.KTF17")

    @patch("fetch_data.requests.get")
    def test_live_request_shape(self, get):
        responses = []
        for name, code in SERIES.items():
            from unittest.mock import Mock
            response = Mock()
            response.json.return_value = {"items": [{
                "Tarih": "2025-1" if "monthly" in name else "03-01-2025",
                code.replace(".", "_"): "40",
            }]}
            responses.append(response)
        get.side_effect = responses
        data = fetch_rates("test-key", date(2025, 1, 1), date(2025, 2, 1))
        self.assertEqual(get.call_count, 3)
        for call in get.call_args_list:
            self.assertEqual(call.kwargs["headers"], {"key": "test-key"})
            self.assertNotIn("test-key", call.args[0])
        self.assertEqual(data.count().tolist(), [1, 1, 1])

    @patch("summary.requests.post")
    def test_ai_request(self, post):
        post.return_value.json.return_value = {
            "candidates": [{"content": {"parts": [{"text": "Rates increased."}]}}]
        }
        self.assertEqual(gemini_summary("Public statistics", "test-key", "gemini-model"),
                         "Rates increased.")
        self.assertEqual(post.call_args.kwargs["headers"], {"x-goog-api-key": "test-key"})
        self.assertNotIn("test-key", post.call_args.args[0])


if __name__ == "__main__":
    unittest.main()
