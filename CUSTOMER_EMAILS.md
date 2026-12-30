# Customer Communication Pack – SwiftShip Logistics

**Prepared:** 30 December 2026  
**Purpose:** Root-cause diagnosis, carrier dispute communication and customer updates.

> The examples below are generated from the supplied synthetic dataset. Confirm original invoice documents, proof of delivery and signed contracts before sending externally.

---

# 1. Root-Cause Analysis

## 1.1 SS-0039 — Cancelled shipment billed by FedEx

- **ERP status:** Cancelled
- **Promised timestamp:** 2026-12-03 15:00:00
- **Tracking history:**
  - PickedUp: 2026-11-29 03:00:00
  - InTransit: 2026-11-29 21:00:00
  - Delivered: 2026-11-30 15:00:00
- **Invoice:** INV-0039
- **Invoiced amount:** USD 129.06
- **Contracted charge:** USD 129.06
- **Flagged exposure:** USD 129.06

**Root cause:**

The ERP marks the shipment as Cancelled, but the billing ledger contains an issued carrier invoice. The full USD 129.06 is flagged for review because the assignment's reconciliation rule treats billing for cancelled shipments as an exception.

The cancellation timestamp and carrier acceptance evidence must be checked to establish whether the charge is contractually valid.

## 1.2 SS-0003 — Duplicate shipment invoice from DHL

- **ERP status:** Active
- **Promised timestamp:** 2026-11-06 03:00:00
- **Tracking history:**
  - PickedUp: 2026-11-03 15:00:00
  - InTransit: 2026-11-04 09:00:00
  - Delivered: 2026-11-05 03:00:00
- **Invoice 1:** INV-0003 — USD 107.07
- **Invoice 2:** INV-DUP-0003 — USD 107.07
- **Contracted charge:** USD 107.07
- **Combined invoiced amount:** USD 214.14
- **Flagged excess:** USD 107.07

**Root cause:**

Two distinct invoice IDs charge the same ERP order for the same amount, while the tracking history shows one delivery sequence.

This indicates a potential duplicate billing issue. Request a credit for USD 107.07 and confirm that no separately authorized shipment exists.

## 1.3 SS-0040 — Delhivery overcharge and late delivery

- **ERP status:** Active
- **Promised timestamp:** 2026-12-01 08:00:00
- **Tracking history:**
  - PickedUp: 2026-11-29 20:00:00
  - InTransit: 2026-11-30 14:00:00
  - Delivered: 2026-12-03 08:00:00
- **Delivery delay:** 48 hours
- **Invoice:** INV-0040
- **Original invoiced amount:** INR 16,237.29
- **Converted demonstration value:** USD 195.63
- **Contracted charge:** USD 144.91
- **Flagged billing excess:** USD 50.72

**Root cause:**

The invoice exceeds the contracted charge by more than the configured 5% demonstration tolerance. Additionally, delivery was recorded 48 hours after the promised timestamp.

Validate the carrier rate-card calculation and applicable SLA remedy before submitting the final dispute.

---

# 2. Carrier Dispute Emails

## 2.1 FedEx — Cancelled shipment billing dispute

**Subject:** Billing Review Requested – SS-0039 / INV-0039

Hello FedEx Billing Team,

During our reconciliation review, we identified a billing exception concerning shipment SS-0039.

Our ERP records show that the shipment is marked as Cancelled, while invoice INV-0039 contains an issued charge of USD 129.06.

**Shipment details:**

- Order ID: SS-0039
- Invoice ID: INV-0039
- Invoiced amount: USD 129.06
- Contracted charge: USD 129.06
- ERP status: Cancelled

Please provide the shipment acceptance records and cancellation evidence so we can establish whether the charge is valid.

If the shipment was cancelled before carrier acceptance, please arrange the applicable credit or invoice adjustment.

We appreciate your assistance in resolving this discrepancy.

Regards,  
SwiftShip Operations

---

## 2.2 DHL — Duplicate invoice dispute

**Subject:** Duplicate Invoice Investigation – SS-0003

Hello DHL Billing Team,

Our reconciliation system has identified a potential duplicate billing issue involving order SS-0003.

The following two invoices appear against the same ERP order:

- Invoice INV-0003: USD 107.07
- Invoice INV-DUP-0003: USD 107.07
- Combined invoiced amount: USD 214.14
- Contracted charge: USD 107.07
- Potential duplicate amount: USD 107.07

The tracking history indicates one shipment delivery sequence.

Please investigate whether the second invoice represents a separately authorized shipment.

If no second shipment was authorized, kindly issue a credit for the duplicate charge of USD 107.07 and provide written confirmation.

We would appreciate the supporting invoice and shipment documentation.

Regards,  
SwiftShip Operations

---

## 2.3 Delhivery — Overcharge and SLA investigation

**Subject:** Billing and SLA Investigation – SS-0040 / INV-0040

Hello Delhivery Billing Team,

Our reconciliation review has identified both a billing discrepancy and a delivery delay concerning order SS-0040.

**Shipment details:**

- Order ID: SS-0040
- Invoice ID: INV-0040
- Original invoiced amount: INR 16,237.29
- Converted demonstration value: USD 195.63
- Contracted charge: USD 144.91
- Identified billing difference: USD 50.72

Our tracking records also show:

- Promised delivery: 1 December 2026, 08:00
- Recorded delivery: 3 December 2026, 08:00
- Recorded delay: 48 hours

Please provide the applicable rate-card calculation and investigate the delivery delay.

Kindly confirm whether a billing adjustment and any contractual SLA remedy apply.

Regards,  
SwiftShip Operations

---

# 3. Customer Update Email

**Subject:** SwiftShip Delivery and Billing Review – Current Findings and Next Steps

Hello,

We have connected the order, carrier-tracking and invoice records in the current review dataset and identified several items requiring carrier validation.

Three order-linked examples are:

- **SS-0039:** An issued invoice of USD 129.06 is present even though the ERP status is Cancelled.
- **SS-0003:** Two invoices total USD 214.14 against a contracted charge of USD 107.07.
- **SS-0040:** Delivery was recorded at 2026-12-03 08:00:00, after the 2026-12-01 08:00:00 promise. The invoice is USD 195.63 against a contracted charge of USD 144.91.

Our immediate next steps are:

1. Validate these records against carrier proof of delivery and signed rate cards.
2. Submit supported billing disputes to the respective carriers.
3. Investigate delayed tracking updates and unmatched records.
4. Assign unresolved discrepancies to the appropriate operational or data owner.
5. Report confirmed credits only after carrier and Finance validation.

These are findings from the supplied demonstration dataset, not confirmed production recoveries.

We will report recovered amounts only after the carrier credits and Finance validation are complete.

Thank you for your patience. We will provide updates as the investigations progress.

Regards,  
SwiftShip Operations

---

# 4. Validation and Communication Notes

Before sending any email externally:

1. Verify the order ID against the ERP.
2. Verify invoice IDs and amounts against the billing ledger.
3. Confirm contracted amounts using signed carrier rate cards.
4. Confirm tracking timestamps against carrier proof of delivery.
5. Verify applicable cancellation and SLA conditions.
6. Obtain Finance approval for disputed amounts.

**Important:** All financial values in this document are demonstration figures derived from the supplied synthetic dataset. Converted USD amounts use the project's demonstration FX rules and should not be treated as approved settlement values.

The three carrier communications are separated by carrier to ensure that each billing team receives only its relevant shipment information.