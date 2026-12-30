# SwiftShip Logistics — Operations Handover

**Prepared:** 30 December 2026  
**Audience:** VP of Operations  
**Scope:** Initial reconciliation of the supplied sample ERP, carrier tracking and billing feeds.

## 1. Executive Diagnosis

The ERP, carrier tracking and billing feeds contain inconsistent date formats, duplicate webhooks, missing carrier information and records that cannot be matched to an ERP order. These data-quality issues create manual investigation, delay exception resolution and increase the risk of incorrect carrier payments.

The reconciliation pipeline currently identifies four exception categories: SLA breaches, billing overcharges, stalled shipments and orphan/conflicting records.

The current sample contains **USD 709.63 in quantified financial exposure across 29 exception records**. This is identified exposure requiring validation and recovery, not money already recovered or confirmed contractual penalties.

## 2. Measured Exposure and Ranked Operational Fixes

| Rank | Priority | Recommended action | Sample exposure |
|---:|---|---|---:|
| 1 | Billing controls | Prevent duplicate invoices and investigate cancelled-shipment and above-rate billing discrepancies. | USD 437.01 |
| 2 | SLA monitoring | Identify shipments approaching their promised delivery deadlines and intervene earlier. | USD 173.62 |
| 3 | Record matching | Match orphan billing and tracking records to valid ERP orders before payment or closure. | USD 99.00 |
| | **Total** | | **USD 709.63** |

### Billing exposure by carrier

| Carrier | Sample exposure |
|---|---:|
| DHL | USD 175.82 |
| FedEx | USD 152.46 |
| Delhivery | USD 86.65 |
| BlueDart | USD 22.08 |

**Monthly savings opportunity:** The sample demonstrates USD 709.63 of potentially addressable exposure. It does not establish a representative monthly run rate. If Finance confirms that the sample represents a typical month and validates the contractual discrepancies, up to USD 709.63 could be treated as a preliminary monthly recovery opportunity. A larger savings forecast should only be made after reviewing a representative production period.

Stalled shipments are operational exceptions but currently carry USD 0 in quantified exposure because the implementation does not assign a defensible financial amount to them.

## 3. What Works on Day 1

The current implementation provides the following operational capabilities:

- Ingests ERP orders, tracking events and invoices into SQLite.
- Handles duplicate identifiers and supports repeat ingestion without multiplying canonical records.
- Retains invalid records in a quarantine table with their source, raw payload and exact rejection reason.
- Detects SLA breaches, billing overcharges, stalled shipments and orphan/conflicting records.
- Calculates exception counts and financial exposure by exception category and carrier.
- Provides a dashboard with filters for carrier, customer tier and exception type.
- Allows an operator to inspect ERP, tracking and invoice information side by side for an exception.

The current seeded dataset contains:
- 60 ERP orders.
- 183 raw tracking records, resulting in 181 canonical tracking events.
- 63 raw invoice records, resulting in 62 canonical invoices.
- 1 quarantined invalid record.
- 29 reconciliation exceptions.
- USD 709.63 in quantified sample exposure.

## 4. Priorities for the Next 30 Days

### Days 1–3: Stabilize and Validate

1. Confirm that the ERP order ID is the shared matching key across ERP, carrier and billing systems.
2. Obtain signed carrier rate cards, SLA definitions, Enterprise and Standard penalty schedules, billing tolerances and the approved foreign-exchange source.
3. Review the quarantine queue daily and assign an owner and resolution status to every record.
4. Validate high-value exceptions against original carrier invoices and proof-of-delivery documents before raising disputes.
5. Confirm that the dashboard's financial calculations match Finance-approved contractual rules.

### Weeks 2–4: Integrate with SwiftShip IT

1. Replace sample CSV and JSON inputs with authenticated ERP exports and monitored carrier webhook endpoints.
2. Agree on event-time semantics, timezone handling, retry policies and unique event ID requirements with each carrier.
3. Implement controlled invoice-to-contract rate-card mapping and an approved daily FX conversion table.
4. Persist reconciliation runs and exception status changes in an audit log.
5. Introduce role-based access, appropriate data-retention controls and operational monitoring.
6. Run the new pipeline in parallel with the existing spreadsheet process before transferring operational ownership.

## 5. Operations Runbook

### Scenario A: Carrier Feed Stops

1. Check the feed heartbeat and identify the last successfully received event timestamp.
2. Open an incident with the carrier and record the affected carrier, incident start time and impacted order range.
3. Preserve the last known shipment state. Never mark an order as delivered without supporting tracking evidence.
4. Request an event replay from the last acknowledged event ID.
5. Deduplicate replayed events using their unique event IDs.
6. Reconcile the backlog and verify that event counts and sample order histories match before closing the incident.

### Scenario B: Quarantined Records Accumulate

1. Filter the quarantine queue by source and rejection reason.
2. Record the number of affected records and identify the oldest unresolved record.
3. Assign the issue to the appropriate ERP, carrier or billing data owner.
4. Correct the upstream mapping or malformed record while preserving the original raw payload.
5. Replay the corrected record only after validation.
6. Confirm that the record enters the canonical table and that its reconciliation status is recalculated.
7. Escalate if the queue grows across two consecutive checks or affects an Enterprise customer order.

## 6. 30-Day Success Measures

| KPI | Target |
|---|---|
| Incoming records accepted or assigned a documented quarantine disposition | At least 99.5% |
| Quarantined records assigned an owner and reason | 100% within one business day |
| Carrier events received within the agreed feed-latency target | At least 95% |
| Invoices exceeding approved rate-card tolerance reviewed before payment | 100% |
| Verified SLA penalty and billing overcharge leakage reduction | At least 25% against a Finance-approved baseline |
| Duplicate canonical records after replay or repeat ingestion | Zero |

These targets should be measured using a documented baseline and reviewed weekly by Operations and Finance.

## 7. Assumptions and Limitations

This implementation uses a demonstration dataset rather than live SwiftShip production data.

The supplied assignment does not include:
- Signed carrier rate cards.
- Contractual SLA penalty schedules.
- An approved FX source and conversion date.
- An approved invoice billing tolerance.

The implementation therefore uses demonstration assumptions, including a 5% billing tolerance, fixed currency conversion rates and Enterprise/Standard SLA exposure multipliers. These must be replaced with approved contractual and Finance-owned values before production use.

The USD 709.63 exposure is an initial reconciliation result, not a confirmed recovery or realized saving. Finance and Operations must validate the underlying records, contractual terms and supporting documents before approving disputes or reporting savings.

**Recommended management action:** Prioritize billing controls first, introduce proactive SLA monitoring second, and establish reliable cross-system record matching third. These actions address the largest quantified sample exposures while improving the reliability of the overall logistics reconciliation process.