# Reconciliation results — seeded demonstration run

Run date: 30 December 2026 (sample dataset; the live app recalculates against its runtime clock).

- ERP orders: 60
- Raw tracking rows: 183; canonical unique tracking events: 181
- Raw invoice rows: 63; canonical unique invoice IDs: 62
- Quarantined records: 1
- Exceptions: 29
- Total quantified exposure: **USD 709.63**

## Exposure by exception type

| Exception type | Count | Exposure |
|---|---:|---:|
| Billing overcharge | 9 | USD 437.01 |
| SLA breach | 12 | USD 173.62 |
| Orphan / conflict | 2 | USD 99.00 |
| Stalled shipment | 6 | USD 0.00 |

## Highest billing exposure by carrier

| Carrier | Exposure |
|---|---:|
| DHL | USD 175.82 |
| FedEx | USD 152.46 |
| Delhivery | USD 86.65 |
| BlueDart | USD 22.08 |

## Interpretation

The first control to implement is invoice validation against the ERP order and approved rate card. Next, use SLA alerts to intervene before promised delivery windows are missed. Third, route unmatched records to a data owner and prevent orphan invoices from being approved. These are seeded-demo figures and must not be represented as SwiftShip's actual monthly savings without validation against production records and signed contracts.
