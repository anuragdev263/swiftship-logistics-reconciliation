import tempfile, unittest
from pathlib import Path
from pipeline import init_db, ingest_orders, ingest_events, ingest_invoices, get_summary, get_exceptions, reconcile

class PipelineTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.db=Path(self.tmp.name)/"test.db"
        self.data=Path(__file__).parent.parent/"data"
        init_db(self.db)
    def tearDown(self): self.tmp.cleanup()
    def test_ingestion_is_idempotent(self):
        ingest_orders(self.data/"orders.csv",self.db)
        ingest_events(self.data/"tracking_events.json",self.db)
        ingest_invoices(self.data/"invoices.csv",self.db)
        first=get_summary(self.db)
        ingest_orders(self.data/"orders.csv",self.db)
        ingest_events(self.data/"tracking_events.json",self.db)
        ingest_invoices(self.data/"invoices.csv",self.db)
        second=get_summary(self.db)
        self.assertEqual(first["orders"],second["orders"])
        with __import__("pipeline").connect(self.db) as con:
            self.assertEqual(con.execute("select count(*) from tracking_events").fetchone()[0],181)
            self.assertEqual(con.execute("select count(*) from invoices").fetchone()[0],62)
    def test_pipeline_creates_all_exception_categories(self):
        ingest_orders(self.data/"orders.csv",self.db)
        ingest_events(self.data/"tracking_events.json",self.db)
        ingest_invoices(self.data/"invoices.csv",self.db)
        reconcile(self.db)
        types={x["exception_type"] for x in get_exceptions(self.db)}
        self.assertIn("SLA breach",types)
        self.assertIn("Billing overcharge",types)
        self.assertIn("Stalled shipment",types)
        self.assertIn("Orphan / conflict",types)
    def test_bad_event_is_quarantined(self):
        ingest_events(self.data/"tracking_events.json",self.db)
        with __import__("pipeline").connect(self.db) as con:
            rows=con.execute("select reason from quarantine").fetchall()
        self.assertTrue(any("Missing required field" in r["reason"] for r in rows))

if __name__=="__main__": unittest.main()
