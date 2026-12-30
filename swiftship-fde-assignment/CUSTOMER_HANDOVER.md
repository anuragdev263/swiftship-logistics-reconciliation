# SwiftShip Logistics — Operations Handover

**Prepared:** 30 December 2026  
**Audience:** VP of Operations  
**Scope:** Initial reconciliation of the supplied sample ERP, carrier tracking and billing feeds.

## Executive diagnosis

The three feeds can be joined using the ERP order ID, but they arrive with inconsistent dates, duplicate webhooks, missing carrier codes and records that do not map to an ERP order. These issues create avoidable manual investigation and make it harder to verify delivery performance and carrier invoices.

The dashboard calculates the current sample exposure from the records in the database. The headline **$ at risk** is the sum of quantified SLA and billing exceptions. Stalled shipments and orphan/conflict records are shown as operational exceptions but carry $0 until the contract or missing order evidence supports a defensible amount. Do not interpret the assignment's stated $18,000/month scenario estimate as a measured result from this sample.

## Measured sample exposure and ranked fixes

The current seeded run flags **USD 709.63** across 29 exception records. This is a sample-data snapshot, not a validated monthly run rate or a realized recovery.

| Rank | Fix to prioritize | Sample exposure |
|---:|---|---:|
| 1 | Billing controls: stop duplicate, cancelled-shipment and above-rate invoices | USD 437.01 |
| 2 | SLA monitoring and earlier intervention on late orders | USD 173.62 |
| 3 | Match orphan billing/tracking records to valid ERP orders before payment or closure | USD 99.00 |

Billing exposure by carrier is DHL USD 175.82, FedEx USD 152.46, Delhivery USD 86.65 and BlueDart USD 22.08. The sample does not support a defensible monthly savings estimate; Finance should validate a representative month and the contract penalty rules before extrapolating. Stalled shipments are counted as operational exceptions but have no assigned dollar value in this implementation.

## What works on Day 1

- ERP orders, tracking events and invoices load into SQLite.
- Duplicate IDs are ignored on repeat ingestion; the same batch can be run again without multiplying records.
- Invalid rows are retained in a quarantine table with their source, raw payload and exact reason.
- The reconciliation pipeline flags SLA breaches, billing overcharges, stalled shipments and orphan/conflicting records.
- The dashboard filters by carrier, customer tier and exception type, and displays source records side by side.

## Priorities for the next 30 days

**Days 1–3 — Stabilize and validate**
1. Confirm the order ID is the shared key across ERP, carrier and billing systems.
2. Obtain the signed carrier rate cards, SLA definitions, Enterprise/Standard penalty schedule, billing tolerance and approved FX source.
3. Review the quarantine queue daily; assign an owner and disposition to every record.
4. Validate the top exceptions against original carrier proof-of-delivery and invoice documents before disputing.

**Weeks 2–4 — Integrate with SwiftShip IT**
1. Replace sample CSV/JSON drops with authenticated, monitored ERP exports and carrier webhook endpoints.
2. Agree event-time semantics, timezone handling, retry policy and a unique event ID contract with each carrier.
3. Add a controlled invoice-to-contract rate-card mapping and an approved daily FX table.
4. Persist reconciliation runs and exception status changes to an audit log; add role-based access and retention controls.
5. Run the new pipeline in parallel with the existing spreadsheet process before switching operational ownership.

## Operations runbook

**If a carrier feed stops**
1. Check the feed heartbeat and last successful event timestamp.
2. Open an incident with the carrier and record the affected carrier, start time and impacted order range.
3. Keep the last known order state; do not mark shipments delivered based on assumptions.
4. Request a replay from the last acknowledged event ID. Deduplicate on event ID when replayed.
5. Reconcile the backlog and close the incident only after event counts and sample order histories match.

**If quarantined records accumulate**
1. Filter the quarantine queue by source and reason; record the count and oldest timestamp.
2. Assign the issue to the ERP, carrier or billing data owner.
3. Correct the source mapping or malformed record upstream; preserve the original raw payload.
4. Replay only after validation. Confirm the record appears in the canonical table and its exception state is recalculated.
5. Escalate if the queue grows for two consecutive checks or affects an Enterprise order.

## 30-day success measures

- At least 99.5% of incoming records accepted or assigned a documented quarantine disposition.
- 100% of quarantined records have an owner and reason within one business day.
- At least 95% of carrier events arrive within the agreed feed-latency target.
- 100% of invoices above the approved rate-card tolerance are reviewed before payment.
- Reduce verified SLA penalty and billing overcharge leakage by at least 25% against a finance-approved baseline.
- Zero duplicate canonical records after replay or repeat ingestion.

## Assumptions and limitations

This is a demonstration dataset, not SwiftShip production data. The assignment does not provide a carrier rate card, penalty schedule, FX source/date or billing tolerance. The implementation exposes demo assumptions in code (5% billing tolerance; fixed conversion rates; Enterprise/Standard SLA exposure multipliers) so they can be replaced with approved contractual rules. No savings claim should be treated as realized until Finance validates the exceptions and tracks recovered dollars.
