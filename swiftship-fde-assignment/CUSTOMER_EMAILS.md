# Customer communication pack

The examples below are generated from the included synthetic dataset. Confirm the source invoice documents and signed contracts before sending externally.

## Root-cause notes — three order-linked exceptions

### 1. SS-0039 — cancelled shipment billed by FedEx
- ERP status: `Cancelled`.
- Promised timestamp in ERP: `2026-12-03 15:00:00`.
- Tracking history: PickedUp `2026-11-29 03:00:00`; InTransit `2026-11-29 21:00:00`; Delivered `2026-11-30 15:00:00`.
- Invoice `INV-0039`: USD 129.06. Contracted charge: USD 129.06.
- Root cause: the ERP marks the shipment cancelled, but the billing ledger still contains an issued carrier invoice. The full USD 129.06 is flagged for review because a cancelled shipment should not be billed under the assignment rule. Confirm whether the cancellation occurred before carrier acceptance.

### 2. SS-0003 — duplicate shipment invoice from DHL
- ERP status: `Active`; promised timestamp: `2026-11-06 03:00:00`.
- Tracking history: PickedUp `2026-11-03 15:00:00`; InTransit `2026-11-04 09:00:00`; Delivered `2026-11-05 03:00:00`.
- Invoice `INV-0003`: USD 107.07; second invoice `INV-DUP-0003`: USD 107.07.
- Contracted charge: USD 107.07; combined invoiced amount: USD 214.14; flagged excess: USD 107.07.
- Root cause: two distinct invoice IDs charge the same ERP order for the same amount. Tracking shows one delivery sequence. Request a credit for the duplicate charge and confirm there was no separately authorized shipment.

### 3. SS-0040 — Delhivery overcharge and late delivery
- ERP status: `Active`; promised timestamp: `2026-12-01 08:00:00`.
- Tracking history: PickedUp `2026-11-29 20:00:00`; InTransit `2026-11-30 14:00:00`; Delivered `2026-12-03 08:00:00` (48 hours after promise).
- Invoice `INV-0040`: INR 16,237.29, converted by the demo rule to USD 195.63.
- Contracted charge: USD 144.91; flagged billing excess: USD 50.72.
- Root cause: the invoice exceeds the contracted amount by more than the 5% demo tolerance, and delivery was recorded after the promised timestamp. Validate the rate-card line and SLA remedy before raising the final dispute.

## Email 1 — carrier dispute notice

**Subject:** SwiftShip invoice and shipment exceptions — review requested

Hello Carrier Billing Team,

SwiftShip’s reconciliation has identified the following records for your review:

1. **SS-0039 / INV-0039:** the ERP order is marked Cancelled, but an issued invoice of **USD 129.06** remains in the ledger. Please provide the shipment acceptance and cancellation evidence or issue the applicable credit.
2. **SS-0003 / INV-0003 and INV-DUP-0003:** two invoice IDs each charge **USD 107.07** against one ERP order. The contracted charge is **USD 107.07**, while the combined invoiced amount is **USD 214.14**. Please confirm the second charge and issue a credit for the duplicate amount if no second shipment was authorized.
3. **SS-0040 / INV-0040:** the invoice converts to **USD 195.63** under the demo FX rule, against a contracted charge of **USD 144.91**. Please provide the rate-card basis for the difference.

Please respond with supporting proof of delivery, shipment references and invoice-level calculations so we can close each item against the contract.

Regards,  
SwiftShip Operations

## Email 2 — customer update

**Subject:** SwiftShip delivery and billing review — current findings and next steps

Hello,

We have connected the order, carrier-tracking and invoice records in the current review dataset and identified several items requiring carrier validation.

Three order-linked examples are:
- **SS-0039:** an issued invoice of **USD 129.06** is present even though the ERP status is Cancelled.
- **SS-0003:** two invoices total **USD 214.14** against a contracted charge of **USD 107.07**.
- **SS-0040:** delivery was recorded at **2026-12-03 08:00:00**, after the **2026-12-01 08:00:00** promise; the invoice is **USD 195.63** against a contracted charge of **USD 144.91**.

Our immediate next step is to validate these records against carrier proof of delivery and the signed rate cards, then submit supported billing disputes. We are also monitoring delayed tracking updates and unmatched records so they can be assigned to the correct data owner.

These are findings from the supplied demonstration dataset, not confirmed production recoveries. We will report recovered amounts only after the carrier credits and Finance validation are complete.

Regards,  
SwiftShip Operations
