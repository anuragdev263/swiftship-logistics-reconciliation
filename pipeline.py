from __future__ import annotations

import csv
import json
import hashlib
import re
import sqlite3

from datetime import datetime, timezone
from pathlib import Path
from typing import Any


DB_PATH = Path(__file__).parent / "swiftship.db"

USD_RATES = {
    "USD": 1.0,
    "INR": 1 / 83.0,
    "EUR": 1.08,
    "GBP": 1.27
}

TOLERANCE = 0.05


class ClosingConnection(sqlite3.Connection):
    """Commit/rollback on context exit and always close the SQLite handle."""

    def __exit__(self, exc_type, exc_value, traceback):
        try:
            return super().__exit__(exc_type, exc_value, traceback)
        finally:
            self.close()


def connect(db_path=DB_PATH):
    con = sqlite3.connect(db_path, factory=ClosingConnection)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys=ON")
    return con


def init_db(db_path=DB_PATH):
    with connect(db_path) as con:
        con.executescript("""
        CREATE TABLE IF NOT EXISTS orders(
            order_id TEXT PRIMARY KEY,
            customer_id TEXT,
            customer_tier TEXT NOT NULL,
            carrier TEXT,
            order_value_usd REAL NOT NULL,
            contracted_charge_usd REAL NOT NULL,
            promised_at TEXT NOT NULL,
            order_status TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS tracking_events(
            event_id TEXT PRIMARY KEY,
            order_id TEXT NOT NULL,
            status TEXT NOT NULL,
            event_at TEXT NOT NULL,
            carrier TEXT
        );

        CREATE TABLE IF NOT EXISTS invoices(
            invoice_id TEXT PRIMARY KEY,
            order_id TEXT NOT NULL,
            carrier TEXT,
            amount_raw TEXT NOT NULL,
            currency TEXT NOT NULL,
            amount_usd REAL NOT NULL,
            invoice_status TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS quarantine(
            fingerprint TEXT PRIMARY KEY,
            source TEXT NOT NULL,
            raw_record TEXT NOT NULL,
            reason TEXT NOT NULL,
            quarantined_at TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS exceptions(
            exception_key TEXT PRIMARY KEY,
            exception_type TEXT NOT NULL,
            order_id TEXT,
            carrier TEXT,
            customer_tier TEXT,
            impact_usd REAL NOT NULL,
            summary TEXT NOT NULL,
            details_json TEXT NOT NULL
        );

        CREATE TABLE IF NOT EXISTS exception_actions(
            action_id INTEGER PRIMARY KEY AUTOINCREMENT,
            exception_key TEXT NOT NULL,
            order_id TEXT,
            action TEXT NOT NULL,
            previous_status TEXT NOT NULL,
            new_status TEXT NOT NULL,
            note TEXT,
            acted_at TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_exception_actions_key
        ON exception_actions(exception_key);
        """)


# ---------------------------------------------------------
# DATA PARSING
# ---------------------------------------------------------

def parse_dt(value: str) -> str:
    value = str(value).strip()

    formats = (
        "%Y-%m-%d %H:%M:%S",
        "%d/%m/%Y %H:%M",
        "%Y-%m-%dT%H:%M:%S",
        "%Y-%m-%d"
    )

    for fmt in formats:
        try:
            return datetime.strptime(value, fmt).strftime(
                "%Y-%m-%d %H:%M:%S"
            )
        except ValueError:
            pass

    raise ValueError(f"Unrecognized date/time format: {value!r}")


def parse_money(raw: str, currency: str) -> float:
    currency = currency.strip().upper()

    if currency not in USD_RATES:
        raise ValueError(f"Unsupported currency: {currency}")

    cleaned = re.sub(r"[^0-9,.-]", "", str(raw)).replace(",", "")

    try:
        amount = float(cleaned)
    except ValueError:
        raise ValueError(f"Invalid invoice amount: {raw!r}")

    if amount < 0:
        raise ValueError("Invoice amount cannot be negative")

    return round(amount * USD_RATES[currency], 2)


# ---------------------------------------------------------
# QUARANTINE INVALID RECORDS
# ---------------------------------------------------------

def quarantine(con, source, raw, reason):
    payload = json.dumps(
        raw,
        sort_keys=True,
        ensure_ascii=False
    )

    fingerprint = hashlib.sha256(
        f"{source}|{payload}|{reason}".encode()
    ).hexdigest()

    con.execute(
        """
        INSERT OR IGNORE INTO quarantine
        (fingerprint, source, raw_record, reason, quarantined_at)
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            fingerprint,
            source,
            payload,
            reason,
            datetime.now(timezone.utc).isoformat()
        )
    )


# ---------------------------------------------------------
# INGEST ERP ORDERS
# ---------------------------------------------------------

def ingest_orders(path, db_path=DB_PATH):

    init_db(db_path)

    inserted = 0
    rejected = 0

    with connect(db_path) as con, open(
        path,
        newline="",
        encoding="utf-8"
    ) as f:

        for row in csv.DictReader(f):

            try:

                required = [
                    "order_id",
                    "customer_tier",
                    "order_value_usd",
                    "contracted_charge_usd",
                    "promised_at",
                    "order_status"
                ]

                missing = [
                    k for k in required
                    if not str(row.get(k, "")).strip()
                ]

                if missing:
                    raise ValueError(
                        "Missing required field(s): "
                        + ", ".join(missing)
                    )

                promised = parse_dt(row["promised_at"])

                value = float(row["order_value_usd"])
                charge = float(row["contracted_charge_usd"])

                if value < 0 or charge < 0:
                    raise ValueError(
                        "Order amounts cannot be negative"
                    )

                cur = con.execute(
                    """
                    INSERT OR IGNORE INTO orders
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        row["order_id"].strip(),
                        row.get("customer_id", ""),
                        row["customer_tier"].strip(),
                        row.get("carrier", "").strip() or None,
                        round(value, 2),
                        round(charge, 2),
                        promised,
                        row["order_status"].strip()
                    )
                )

                inserted += cur.rowcount

            except Exception as e:

                quarantine(
                    con,
                    "erp_orders",
                    row,
                    str(e)
                )

                rejected += 1

    return inserted, rejected


# ---------------------------------------------------------
# INGEST TRACKING EVENTS
# ---------------------------------------------------------

def ingest_events(path, db_path=DB_PATH):

    init_db(db_path)

    inserted = 0
    rejected = 0

    with connect(db_path) as con, open(
        path,
        encoding="utf-8"
    ) as f:

        records = json.load(f)

        for row in records:

            try:

                required = [
                    "event_id",
                    "order_id",
                    "status",
                    "event_at"
                ]

                missing = [
                    k for k in required
                    if not str(row.get(k, "")).strip()
                ]

                if missing:
                    raise ValueError(
                        "Missing required field(s): "
                        + ", ".join(missing)
                    )

                event_at = parse_dt(row["event_at"])

                cur = con.execute(
                    """
                    INSERT OR IGNORE INTO tracking_events
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        row["event_id"].strip(),
                        row["order_id"].strip(),
                        row["status"].strip(),
                        event_at,
                        row.get("carrier", "")
                    )
                )

                inserted += cur.rowcount

            except Exception as e:

                quarantine(
                    con,
                    "tracking_events",
                    row,
                    str(e)
                )

                rejected += 1

    return inserted, rejected


# ---------------------------------------------------------
# INGEST INVOICES
# ---------------------------------------------------------

def ingest_invoices(path, db_path=DB_PATH):

    init_db(db_path)

    inserted = 0
    rejected = 0

    with connect(db_path) as con, open(
        path,
        newline="",
        encoding="utf-8"
    ) as f:

        for row in csv.DictReader(f):

            try:

                required = [
                    "invoice_id",
                    "order_id",
                    "amount",
                    "currency",
                    "invoice_status"
                ]

                missing = [
                    k for k in required
                    if not str(row.get(k, "")).strip()
                ]

                if missing:
                    raise ValueError(
                        "Missing required field(s): "
                        + ", ".join(missing)
                    )

                amount_usd = parse_money(
                    row["amount"],
                    row["currency"]
                )

                cur = con.execute(
                    """
                    INSERT OR IGNORE INTO invoices
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        row["invoice_id"].strip(),
                        row["order_id"].strip(),
                        row.get("carrier", ""),
                        row["amount"].strip(),
                        row["currency"].strip().upper(),
                        amount_usd,
                        row["invoice_status"].strip()
                    )
                )

                inserted += cur.rowcount

            except Exception as e:

                quarantine(
                    con,
                    "billing_invoices",
                    row,
                    str(e)
                )

                rejected += 1

    return inserted, rejected


# ---------------------------------------------------------
# RUN COMPLETE PIPELINE
# ---------------------------------------------------------

def run_pipeline(data_dir=None, db_path=DB_PATH):

    data_dir = Path(
        data_dir or Path(__file__).parent / "data"
    )

    init_db(db_path)

    stats = {}

    stats["orders"] = ingest_orders(
        data_dir / "orders.csv",
        db_path
    )

    stats["events"] = ingest_events(
        data_dir / "tracking_events.json",
        db_path
    )

    stats["invoices"] = ingest_invoices(
        data_dir / "invoices.csv",
        db_path
    )

    reconcile(db_path)

    return stats


# ---------------------------------------------------------
# RECONCILIATION ENGINE
# ---------------------------------------------------------

def reconcile(db_path=DB_PATH, now=None):

    now = now or datetime.now()

    with connect(db_path) as con:

        con.execute("DELETE FROM exceptions")

        orders = {
            r["order_id"]: dict(r)
            for r in con.execute("SELECT * FROM orders")
        }

        event_rows = list(
            con.execute(
                """
                SELECT *
                FROM tracking_events
                ORDER BY event_at ASC, event_id ASC
                """
            )
        )

        events_by = {}

        for e in event_rows:
            events_by.setdefault(
                e["order_id"], []
            ).append(dict(e))

        invoices_by = {}

        for inv in con.execute(
            "SELECT * FROM invoices ORDER BY invoice_id"
        ):
            invoices_by.setdefault(
                inv["order_id"], []
            ).append(dict(inv))

        # -------------------------------------------------
        # CENTRALIZED EXCEPTION INSERTION
        # -------------------------------------------------

        def add(
            kind,
            order_id,
            carrier,
            tier,
            impact,
            summary,
            details
        ):

            # Preserve details already supplied by detector.
            complete_details = dict(details or {})

            # Attach all available ERP, tracking and invoice data.
            if order_id:

                if order_id in orders:
                    complete_details.setdefault(
                        "order",
                        orders[order_id]
                    )

                complete_details.setdefault(
                    "tracking_events",
                    events_by.get(order_id, [])
                )

                complete_details.setdefault(
                    "invoices",
                    invoices_by.get(order_id, [])
                )

            key = (
                f"{kind}:{order_id or 'NONE'}:"
                f"{hashlib.md5(summary.encode()).hexdigest()[:10]}"
            )

            con.execute(
                """
                INSERT OR REPLACE INTO exceptions
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    key,
                    kind,
                    order_id,
                    carrier,
                    tier,
                    round(max(0, impact), 2),
                    summary,
                    json.dumps(
                        complete_details,
                        default=str
                    )
                )
            )

        # -------------------------------------------------
        # ORPHAN TRACKING RECORDS
        # -------------------------------------------------

        for oid, evs in events_by.items():

            if oid not in orders:

                add(
                    "Orphan / conflict",
                    oid,
                    evs[-1].get("carrier"),
                    None,
                    0,
                    f"Tracking record references unknown ERP order {oid}.",
                    {
                        "tracking_events": evs
                    }
                )

        # -------------------------------------------------
        # ORPHAN INVOICES
        # -------------------------------------------------

        for oid, invs in invoices_by.items():

            if oid not in orders:

                add(
                    "Orphan / conflict",
                    oid,
                    invs[0].get("carrier"),
                    None,
                    sum(x["amount_usd"] for x in invs),
                    f"Invoice record references unknown ERP order {oid}.",
                    {
                        "invoices": invs
                    }
                )

        # -------------------------------------------------
        # RECONCILE EACH VALID ERP ORDER
        # -------------------------------------------------

        for oid, o in orders.items():

            evs = events_by.get(oid, [])
            invs = invoices_by.get(oid, [])

            carrier = (
                o["carrier"]
                or (
                    evs[-1]["carrier"]
                    if evs else "Unknown"
                )
            )

            # ---------------------------------------------
            # 1. CONTRADICTORY TRACKING STATUS
            # ---------------------------------------------

            if evs:

                delivered_at = [
                    e["event_at"]
                    for e in evs
                    if e["status"].lower() == "delivered"
                ]

                later_non = [
                    e for e in evs
                    if delivered_at
                    and e["event_at"] > max(delivered_at)
                    and e["status"].lower() != "delivered"
                ]

                if later_non:

                    add(
                        "Orphan / conflict",
                        oid,
                        carrier,
                        o["customer_tier"],
                        0,
                        f"Tracking status conflicts after delivery for {oid}.",
                        {
                            "order": o,
                            "tracking_events": evs,
                            "conflicting_events": later_non
                        }
                    )

            # ---------------------------------------------
            # 2. SLA BREACH
            # ---------------------------------------------

            delivered = [
                e for e in evs
                if e["status"].lower() == "delivered"
            ]

            latest_status = (
                evs[-1]["status"].lower()
                if evs else "unknown"
            )

            promised = datetime.strptime(
                o["promised_at"],
                "%Y-%m-%d %H:%M:%S"
            )

            late = bool(
                delivered
                and max(
                    datetime.strptime(
                        e["event_at"],
                        "%Y-%m-%d %H:%M:%S"
                    )
                    for e in delivered
                ) > promised
            )

            overdue = (
                not delivered
                and now > promised
            )

            if late or overdue:

                impact = round(
                    o["contracted_charge_usd"]
                    * (
                        0.20
                        if o["customer_tier"] == "Enterprise"
                        else 0.10
                    ),
                    2
                )

                add(
                    "SLA breach",
                    oid,
                    carrier,
                    o["customer_tier"],
                    impact,
                    (
                        f"{o['customer_tier']} order {oid} "
                        "missed its promised delivery window."
                    ),
                    {
                        "order": o,
                        "tracking_events": evs,
                        "promised_at": o["promised_at"],
                        "delivered_at": [
                            e["event_at"]
                            for e in delivered
                        ]
                    }
                )

            # ---------------------------------------------
            # 3. STALLED SHIPMENT
            # ---------------------------------------------

            if evs and latest_status in (
                "pickedup",
                "intransit",
                "delayed",
                "outfordelivery"
            ):

                last = datetime.strptime(
                    evs[-1]["event_at"],
                    "%Y-%m-%d %H:%M:%S"
                )

                if (
                    now - last
                ).total_seconds() > 48 * 3600:

                    add(
                        "Stalled shipment",
                        oid,
                        carrier,
                        o["customer_tier"],
                        0,
                        (
                            f"No tracking update for more than "
                            f"48 hours on {oid}."
                        ),
                        {
                            "order": o,
                            "tracking_events": evs,
                            "last_update": evs[-1]["event_at"]
                        }
                    )

            # ---------------------------------------------
            # 4. BILLING OVERCHARGE
            # ---------------------------------------------

            if invs:

                total = sum(
                    x["amount_usd"]
                    for x in invs
                )

                duplicate_count = len(invs)

                if o["order_status"].lower() == "cancelled":

                    add(
                        "Billing overcharge",
                        oid,
                        carrier,
                        o["customer_tier"],
                        total,
                        f"Invoice found for cancelled shipment {oid}.",
                        {
                            "order": o,
                            "invoices": invs
                        }
                    )

                elif (
                    total
                    > o["contracted_charge_usd"]
                    * (1 + TOLERANCE)
                ):

                    impact = round(
                        total - o["contracted_charge_usd"],
                        2
                    )

                    add(
                        "Billing overcharge",
                        oid,
                        carrier,
                        o["customer_tier"],
                        impact,
                        (
                            f"Invoice total for {oid} exceeds "
                            f"contracted charge by more than "
                            f"{TOLERANCE:.0%}."
                        ),
                        {
                            "order": o,
                            "invoices": invs,
                            "invoice_total_usd": round(total, 2)
                        }
                    )

        return con.execute(
            "SELECT COUNT(*) FROM exceptions"
        ).fetchone()[0]


# ---------------------------------------------------------
# DASHBOARD SUMMARY
# ---------------------------------------------------------

def get_summary(db_path=DB_PATH):

    with connect(db_path) as con:

        total = con.execute(
            """
            SELECT COALESCE(SUM(impact_usd), 0)
            FROM exceptions
            """
        ).fetchone()[0]

        counts = con.execute(
            "SELECT COUNT(*) FROM exceptions"
        ).fetchone()[0]

        q = con.execute(
            "SELECT COUNT(*) FROM quarantine"
        ).fetchone()[0]

        sla = con.execute(
            """
            SELECT COUNT(DISTINCT order_id)
            FROM exceptions
            WHERE exception_type = 'SLA breach'
            """
        ).fetchone()[0]

        over = con.execute(
            """
            SELECT COUNT(*)
            FROM exceptions
            WHERE exception_type = 'Billing overcharge'
            """
        ).fetchone()[0]

        order_count = con.execute(
            "SELECT COUNT(*) FROM orders"
        ).fetchone()[0]

        sla_rate = (
            round((sla / order_count) * 100, 2)
            if order_count else 0.0
        )

        return {
            "risk_usd": round(total, 2),
            "exception_count": counts,
            "quarantined": q,
            "sla_breaches": sla,
            "sla_breach_rate": sla_rate,
            "overcharges": over,
            "orders": order_count
        }


# ---------------------------------------------------------
# FETCH EXCEPTIONS
# ---------------------------------------------------------

def get_exceptions(db_path=DB_PATH):

    with connect(db_path) as con:

        return [
            dict(r)
            for r in con.execute(
                """
                SELECT *
                FROM exceptions
                ORDER BY impact_usd DESC, exception_type
                """
            )
        ]


# ---------------------------------------------------------
# EXCEPTION ACTIONS / AUDIT HISTORY
# ---------------------------------------------------------

ALLOWED_EXCEPTION_ACTIONS = {
    "Approve Dispute": "Dispute Approved",
    "Mark Resolved": "Resolved",
    "Escalate": "Escalated",
}


def record_exception_action(
    exception_key: str,
    order_id: str | None,
    action: str,
    note: str = "",
    db_path=DB_PATH,
):
    """Persist an operational action without changing reconciliation data."""
    if action not in ALLOWED_EXCEPTION_ACTIONS:
        raise ValueError(f"Unsupported exception action: {action}")

    new_status = ALLOWED_EXCEPTION_ACTIONS[action]

    with connect(db_path) as con:
        latest = con.execute(
            """
            SELECT new_status
            FROM exception_actions
            WHERE exception_key = ?
            ORDER BY action_id DESC
            LIMIT 1
            """,
            (exception_key,),
        ).fetchone()

        previous_status = latest["new_status"] if latest else "Open"

        con.execute(
            """
            INSERT INTO exception_actions
            (exception_key, order_id, action, previous_status,
             new_status, note, acted_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                exception_key,
                order_id,
                action,
                previous_status,
                new_status,
                note.strip(),
                datetime.now(timezone.utc).isoformat(timespec="seconds"),
            ),
        )

    return new_status


def get_exception_action_status(exception_key: str, db_path=DB_PATH):
    """Return the latest workflow status for one exception."""
    with connect(db_path) as con:
        row = con.execute(
            """
            SELECT new_status, acted_at
            FROM exception_actions
            WHERE exception_key = ?
            ORDER BY action_id DESC
            LIMIT 1
            """,
            (exception_key,),
        ).fetchone()

    if row is None:
        return {"status": "Open", "updated_at": None}

    return {"status": row["new_status"], "updated_at": row["acted_at"]}


def get_action_history(exception_key: str, db_path=DB_PATH):
    """Return the chronological audit history for one exception."""
    with connect(db_path) as con:
        return [
            dict(row)
            for row in con.execute(
                """
                SELECT action, previous_status, new_status, note, acted_at
                FROM exception_actions
                WHERE exception_key = ?
                ORDER BY action_id DESC
                """,
                (exception_key,),
            )
        ]


# ---------------------------------------------------------
# MAIN EXECUTION
# ---------------------------------------------------------

if __name__ == "__main__":

    result = run_pipeline()

    print(
        "Ingestion results (inserted, quarantined):",
        result
    )

    print(
        "Summary:",
        get_summary()
    )