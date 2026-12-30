import json
import tempfile
import unittest
from collections import Counter
from pathlib import Path

import pipeline


class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.db = Path(self.tmp.name) / "test.db"
        self.data = Path(__file__).parent.parent / "data"
        pipeline.init_db(self.db)

    def tearDown(self):
        self.tmp.cleanup()

    def load_once(self):
        return pipeline.run_pipeline(self.data, self.db)

    def test_required_dataset_sizes_and_ingestion(self):
        result = self.load_once()
        self.assertEqual(result["orders"][0], 60)
        self.assertEqual(result["events"][0], 181)
        self.assertEqual(result["invoices"][0], 62)
        with pipeline.connect(self.db) as con:
            self.assertEqual(con.execute("SELECT COUNT(*) FROM orders").fetchone()[0], 60)
            self.assertEqual(con.execute("SELECT COUNT(*) FROM tracking_events").fetchone()[0], 181)
            self.assertEqual(con.execute("SELECT COUNT(*) FROM invoices").fetchone()[0], 62)

    def test_repeat_ingestion_does_not_duplicate_canonical_records_or_quarantine(self):
        self.load_once()
        first = pipeline.get_summary(self.db)
        second_result = self.load_once()
        second = pipeline.get_summary(self.db)

        self.assertEqual(second_result["orders"][0], 0)
        self.assertEqual(second_result["events"][0], 0)
        self.assertEqual(second_result["invoices"][0], 0)
        self.assertEqual(first["orders"], second["orders"])
        self.assertEqual(first["exception_count"], second["exception_count"])
        self.assertEqual(first["risk_usd"], second["risk_usd"])
        self.assertEqual(first["quarantined"], 1)
        self.assertEqual(second["quarantined"], 1)

    def test_duplicate_event_and_invoice_ids_are_deduplicated(self):
        with (self.data / "tracking_events.json").open(encoding="utf-8") as handle:
            raw_events = json.load(handle)
        event_ids = [row["event_id"] for row in raw_events if row.get("event_id")]
        self.assertGreater(len(event_ids), len(set(event_ids)))

        self.load_once()
        with pipeline.connect(self.db) as con:
            total_events = con.execute("SELECT COUNT(*) FROM tracking_events").fetchone()[0]
            unique_events = con.execute("SELECT COUNT(DISTINCT event_id) FROM tracking_events").fetchone()[0]
            total_invoices = con.execute("SELECT COUNT(*) FROM invoices").fetchone()[0]
            unique_invoices = con.execute("SELECT COUNT(DISTINCT invoice_id) FROM invoices").fetchone()[0]
        self.assertEqual(total_events, unique_events)
        self.assertEqual(total_invoices, unique_invoices)

    def test_bad_event_is_quarantined_with_reason_and_not_duplicated(self):
        self.load_once()
        self.load_once()
        with pipeline.connect(self.db) as con:
            rows = con.execute("SELECT source, raw_record, reason FROM quarantine").fetchall()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["source"], "tracking_events")
        self.assertIn("Missing required field(s): order_id", rows[0]["reason"])
        self.assertIn('"event_id"', rows[0]["raw_record"])

    def test_all_four_required_exception_categories_exist(self):
        self.load_once()
        types = {row["exception_type"] for row in pipeline.get_exceptions(self.db)}
        self.assertEqual(types, {
            "SLA breach", "Billing overcharge", "Stalled shipment", "Orphan / conflict"
        })

    def test_sla_breach_rate_is_calculated_from_distinct_orders(self):
        self.load_once()
        summary = pipeline.get_summary(self.db)
        self.assertEqual(summary["sla_breaches"], 12)
        self.assertEqual(summary["orders"], 60)
        self.assertEqual(summary["sla_breach_rate"], 20.0)

    def test_orphan_invoice_is_detected_with_its_financial_amount(self):
        self.load_once()
        orphan = [row for row in pipeline.get_exceptions(self.db)
                  if row["order_id"] == "SS-8888" and row["exception_type"] == "Orphan / conflict"]
        self.assertEqual(len(orphan), 1)
        self.assertEqual(orphan[0]["impact_usd"], 99.0)

    def test_seed_data_contains_out_of_order_tracking_events(self):
        with (self.data / "tracking_events.json").open(encoding="utf-8") as handle:
            events = json.load(handle)
        by_order = {}
        for event in events:
            if event.get("order_id") and event.get("event_at"):
                by_order.setdefault(event["order_id"], []).append(
                    pipeline.parse_dt(event["event_at"])
                )
        self.assertTrue(any(times != sorted(times) for times in by_order.values()))

    def test_seed_data_contains_mixed_dates_currencies_and_orphans(self):
        with (self.data / "orders.csv").open(encoding="utf-8", newline="") as handle:
            orders = list(__import__("csv").DictReader(handle))
        with (self.data / "tracking_events.json").open(encoding="utf-8") as handle:
            events = json.load(handle)
        with (self.data / "invoices.csv").open(encoding="utf-8", newline="") as handle:
            invoices = list(__import__("csv").DictReader(handle))

        date_values = [row["promised_at"] for row in orders if row.get("promised_at")]
        self.assertGreater(len({"slash" if "/" in value else "iso" for value in date_values}), 1)
        self.assertGreater(len({row["currency"] for row in invoices}), 1)

        order_ids = {row["order_id"] for row in orders}
        has_orphan_event = any(row.get("order_id") not in order_ids for row in events if row.get("order_id"))
        has_orphan_invoice = any(row.get("order_id") not in order_ids for row in invoices if row.get("order_id"))
        self.assertTrue(has_orphan_event or has_orphan_invoice)

    def test_date_and_currency_parsers_accept_supported_formats(self):
        self.assertEqual(pipeline.parse_dt("30/12/2026 14:30"), "2026-12-30 14:30:00")
        self.assertEqual(pipeline.parse_dt("2026-12-30"), "2026-12-30 00:00:00")
        self.assertEqual(pipeline.parse_money("₹16,237.29", "INR"), 195.63)
        self.assertEqual(pipeline.parse_money("$100.00", "USD"), 100.0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
