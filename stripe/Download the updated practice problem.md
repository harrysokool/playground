# Payment Event Processing: Progressive Practice Assessment

> **Important:** This is a reconstructed practice assessment, not the original Stripe OA. The remembered details are: Part 1 involved payment events, repeated records shown through examples, and `"-"` for missing or non-applicable values; Part 2 involved out-of-order events; and Part 4 was merchant-related. The original prompt apparently did not explicitly define a duplicate key, so this document separates remembered behavior from practice assumptions. Part 3 is reconstructed, and Parts 5–8 are additional extensions for thorough practice.

## Objective

Implement an event-processing system that converts raw payment events into payment and merchant summaries.

Each part builds on the previous part. Do not redesign the input format between parts. Extend your existing solution while preserving all earlier behavior.

## Function Signature

```cpp
vector<string> processEvents(const vector<string>& events);
```

## Input Format

Each event is a comma-separated string containing seven fields:

```text
event_id,event_time,payment_id,merchant_id,event_type,amount,currency
```

### Fields

| Field | Description |
|---|---|
| `event_id` | Unique event identifier |
| `event_time` | Integer timestamp |
| `payment_id` | Payment identifier |
| `merchant_id` | Merchant identifier |
| `event_type` | Event operation |
| `amount` | Non-negative integer in the currency's smallest unit, or `-` when not applicable |
| `currency` | Three-letter currency code |

Example:

```text
E17,1050,P100,M20,CAPTURE,4000,HKD
```

Amounts use the smallest currency unit. For example, `4000` represents HKD 40.00.

## Missing and Non-applicable Values

The literal `-` represents a missing or non-applicable value. It is not the number zero and must not be parsed as an integer.

Examples:

```text
E1,100,P1,M1,CREATE,-,HKD
E2,110,P1,M1,AUTHORIZE,10000,HKD
```

For this practice version:

- `CREATE`, `VOID`, and other events that do not require an amount use `-`.
- `AUTHORIZE`, `CAPTURE`, `REFUND`, and monetary dispute events require a numeric amount.
- If a required field contains `-`, treat the event as invalid.
- If an output value is genuinely unavailable rather than numerically zero, output `-`.
- A monetary total that exists but has no activity is `0`, not `-`.

## Remembered Behavior Versus Practice Assumptions

### Remembered from the original assessment

- Missing or non-applicable input values were represented by `-`.
- Repeated events should not be counted twice, based on examples.
- The original prompt did not clearly state a formal duplicate rule.

### Explicit assumption used in this practice version

Two records are duplicates only when all seven fields are identical. Process the first identical record and ignore later identical copies.

This exact-record rule is intentionally used for implementation practice. It should not be treated as a claim about the original OA.

## Common Assumptions

- A field never contains a comma.
- Every event contains exactly seven fields.
- Numeric values fit in a signed 64-bit integer.
- A payment belongs to one merchant and one currency.
- Unless a part says otherwise, invalid events are ignored.
- Output strings use commas without spaces.
- Output must be deterministic.

---

# Part 1: Basic Payment Aggregation and Deduplication

## Supported Events

- `CREATE`
- `AUTHORIZE`
- `CAPTURE`

## Requirements

Process events in the order supplied.

### Deduplication

The original assessment appears to have demonstrated repeated events through examples without formally defining event identity.

For this practice version, two records are duplicates only when the complete seven-field strings are identical after parsing. Process the first occurrence and ignore later identical records.

Example:

```text
E2,101,P1,M1,AUTHORIZE,10000,HKD
E2,101,P1,M1,AUTHORIZE,10000,HKD
```

The authorized amount is `10000`, not `20000`.

Records sharing only an event ID, timestamp, or payment ID are not automatically duplicates in Parts 1–5. Part 6 later introduces explicit idempotency-conflict handling.

### State Rules

1. `CREATE`
   - Creates a payment.
   - Its amount must be `-`.
   - Duplicate `CREATE` records are ignored under the exact-record rule.

2. `AUTHORIZE`
   - Valid only after `CREATE`.
   - Sets `authorized_amount` to the event amount.
   - Only the first valid authorization is accepted.

3. `CAPTURE`
   - Valid only after `AUTHORIZE`.
   - Multiple captures are allowed.
   - Add the amount to `captured_amount`.
   - Ignore a capture if the new total would exceed `authorized_amount`.

### Status Rules

| Condition | Status |
|---|---|
| Created but not authorized | `CREATED` |
| Authorized with no capture | `AUTHORIZED` |
| `0 < captured < authorized` | `PARTIALLY_CAPTURED` |
| `captured == authorized` | `SUCCESSFUL` |

### Output

Return one string per created payment, sorted by `payment_id`:

```text
payment_id,status,authorized_amount,captured_amount
```

### Example

Input:

```text
E1,100,P1,M1,CREATE,-,HKD
E2,101,P1,M1,AUTHORIZE,10000,HKD
E2,101,P1,M1,AUTHORIZE,10000,HKD
E3,102,P1,M1,CAPTURE,4000,HKD
E4,103,P1,M1,CAPTURE,2000,HKD
```

Output:

```text
P1,PARTIALLY_CAPTURED,10000,6000
```

---

# Part 2: Out-of-Order Events

Events may now arrive in any order. The order in the input list is not the processing order.

## Requirements

1. Deduplicate exact seven-field records using the Part 1 practice rule.
2. Group events by `payment_id`.
3. Process each payment's events by ascending `event_time`.
4. When two events for the same payment have the same timestamp, process the event that appeared earlier in the original input first.
5. Apply all Part 1 state-transition rules after sorting.

Deduplication must happen before processing. Retain the first identical record in the original input.

### Example

Input:

```text
E3,300,P1,M1,CAPTURE,5000,HKD
E1,100,P1,M1,CREATE,-,HKD
E2,200,P1,M1,AUTHORIZE,10000,HKD
E4,250,P1,M1,CAPTURE,2000,HKD
```

Processing order:

```text
CREATE at 100
AUTHORIZE at 200
CAPTURE at 250
CAPTURE at 300
```

Output:

```text
P1,PARTIALLY_CAPTURED,10000,7000
```

### Same-Timestamp Example

Input:

```text
E1,100,P1,M1,CREATE,-,HKD
E3,200,P1,M1,CAPTURE,5000,HKD
E2,200,P1,M1,AUTHORIZE,10000,HKD
```

The capture appears before the authorization and has the same time, so it is ignored.

Output:

```text
P1,AUTHORIZED,10000,0
```

---

# Part 3: Reversals, Refunds, and Invalid Transitions

> This part is reconstructed for practice because the original Part 3 details are unknown.

## New Events

- `VOID`
- `REFUND`

## New Stored Values

For each payment, also track:

- `voided_amount`
- `refunded_amount`

## Event Rules

### `VOID`

Releases an uncaptured authorized amount.

- Valid only after authorization.
- Invalid after the payment is fully captured.
- Valid only once.
- The event amount must be `-`.
- Set:

```text
voided_amount = authorized_amount - captured_amount
```

- Ignore all later `CAPTURE` events.

### `REFUND`

Returns captured money to the customer.

- Valid only when `captured_amount > refunded_amount`.
- Multiple refunds are allowed.
- Ignore a refund if it would make `refunded_amount > captured_amount`.
- Refunds may occur after a partial capture, full capture, or void of the remaining authorization.

## Status Precedence

Evaluate status from top to bottom. The first matching condition wins.

| Priority | Condition | Status |
|---:|---|---|
| 1 | `refunded == captured` and `captured > 0` | `REFUNDED` |
| 2 | `0 < refunded < captured` | `PARTIALLY_REFUNDED` |
| 3 | Voided and `captured > 0` | `PARTIALLY_CAPTURED_VOIDED` |
| 4 | Voided and `captured == 0` | `VOIDED` |
| 5 | `captured == authorized` | `SUCCESSFUL` |
| 6 | `0 < captured < authorized` | `PARTIALLY_CAPTURED` |
| 7 | Authorized | `AUTHORIZED` |
| 8 | Otherwise | `CREATED` |

## Output

```text
payment_id,status,authorized_amount,captured_amount,voided_amount,refunded_amount,net_amount
```

Where:

```text
net_amount = captured_amount - refunded_amount
```

### Example

Input:

```text
E1,100,P1,M1,CREATE,-,HKD
E2,200,P1,M1,AUTHORIZE,10000,HKD
E3,300,P1,M1,CAPTURE,6000,HKD
E4,400,P1,M1,VOID,-,HKD
E5,500,P1,M1,CAPTURE,1000,HKD
E6,600,P1,M1,REFUND,2000,HKD
```

Output:

```text
P1,PARTIALLY_REFUNDED,10000,6000,4000,2000,4000
```

`E5` is ignored because the uncaptured authorization was already voided.

---

# Part 4: Merchant Aggregation

In addition to payment summaries, produce merchant summaries.

## Merchant Grouping

Group payments using:

```text
merchant_id,currency
```

Do not combine different currencies.

## Payment Output

Return payment records first, sorted by `payment_id`:

```text
PAYMENT,payment_id,merchant_id,currency,status,authorized_amount,captured_amount,voided_amount,refunded_amount,net_amount
```

## Merchant Output

After all payment records, return merchant records sorted by `merchant_id`, then `currency`:

```text
MERCHANT,merchant_id,currency,payment_count,total_authorized,total_captured,total_voided,total_refunded,total_net
```

### Aggregation Rules

- `payment_count`: number of valid created payments.
- Monetary fields are sums of final payment values.
- Ignored and duplicate events do not change merchant totals.

### Example

Input:

```text
E1,100,P1,M1,CREATE,-,HKD
E2,110,P1,M1,AUTHORIZE,10000,HKD
E3,120,P1,M1,CAPTURE,10000,HKD
E4,200,P2,M1,CREATE,-,HKD
E5,210,P2,M1,AUTHORIZE,8000,HKD
E6,220,P2,M1,CAPTURE,5000,HKD
E7,230,P2,M1,VOID,-,HKD
E8,240,P2,M1,REFUND,1000,HKD
```

Output:

```text
PAYMENT,P1,M1,HKD,SUCCESSFUL,10000,10000,0,0,10000
PAYMENT,P2,M1,HKD,PARTIALLY_REFUNDED,8000,5000,3000,1000,4000
MERCHANT,M1,HKD,2,18000,15000,3000,1000,14000
```

---

# Part 5: Disputes

Add a dispute lifecycle without changing earlier behavior.

## New Events

- `DISPUTE_OPEN`
- `DISPUTE_WON`
- `DISPUTE_LOST`

## New Stored Values

- `open_dispute_amount`
- `lost_dispute_amount`

## Rules

### `DISPUTE_OPEN`

- Valid only if no dispute is currently open.
- Amount must be positive.
- Amount cannot exceed:

```text
captured_amount - refunded_amount - lost_dispute_amount
```

- Store the amount as `open_dispute_amount`.

### `DISPUTE_WON`

- Valid only if a dispute is open.
- The event amount must equal `open_dispute_amount`.
- Clear the open dispute.
- Do not reduce the merchant's net amount.

### `DISPUTE_LOST`

- Valid only if a dispute is open.
- The event amount must equal `open_dispute_amount`.
- Add it to `lost_dispute_amount`.
- Clear the open dispute.

A payment can have multiple disputes over time, but only one may be open at once.

## Status Override

- If a dispute is open, status is `DISPUTED`.
- Otherwise, if `lost_dispute_amount > 0`, status is `DISPUTE_LOST` unless the remaining net amount is `0`, in which case status is `FULLY_REVERSED`.
- Otherwise, use the Part 3 status.

## Updated Net Amount

```text
net_amount = captured_amount - refunded_amount - lost_dispute_amount
```

## Updated Outputs

Payment:

```text
PAYMENT,payment_id,merchant_id,currency,status,authorized_amount,captured_amount,refunded_amount,lost_dispute_amount,net_amount
```

Merchant:

```text
MERCHANT,merchant_id,currency,payment_count,total_authorized,total_captured,total_refunded,total_dispute_lost,total_net
```

---

# Part 6: Idempotency Conflicts and Error Reporting

Previously, exact duplicate records were silently ignored and other invalid events were also ignored. Now add formal event-ID idempotency and report processing errors.

## Idempotency Conflict

From Part 6 onward, the idempotency key is `(event_id, payment_id)`. Records with the same key are exact duplicates only if all seven fields match.

If the key matches but another field differs:

- Retain the first event.
- Ignore the later event.
- Produce an `IDEMPOTENCY_CONFLICT` error for the later event.

## Other Errors

Report these error codes:

| Situation | Error code |
|---|---|
| Event refers to a payment before valid `CREATE` | `PAYMENT_NOT_FOUND` |
| Merchant or currency differs from the payment's `CREATE` event | `PAYMENT_METADATA_MISMATCH` |
| Event violates the payment lifecycle | `INVALID_STATE_TRANSITION` |
| Amount is negative or violates an event's amount rule | `INVALID_AMOUNT` |
| Event has an unknown type | `UNKNOWN_EVENT_TYPE` |
| Same `(event_id, payment_id)` key but different content | `IDEMPOTENCY_CONFLICT` |

## Error Output

After payment records and before merchant records, return errors in original input order:

```text
ERROR,input_index,event_id,payment_id,error_code
```

`input_index` is zero-based.

Invalid events never affect payment or merchant totals.

### Example

Input:

```text
E1,100,P1,M1,CREATE,-,HKD
E2,200,P1,M1,AUTHORIZE,10000,HKD
E2,200,P1,M1,AUTHORIZE,12000,HKD
E3,300,P1,M2,CAPTURE,5000,HKD
```

Error output:

```text
ERROR,2,E2,P1,IDEMPOTENCY_CONFLICT
ERROR,3,E3,P1,PAYMENT_METADATA_MISMATCH
```

---

# Part 7: Authorization Expiry and Time-Based Processing

Add a time-dependent rule.

## New Rule

An uncaptured authorization expires exactly `604800` seconds after its successful authorization, equivalent to seven days.

For an event at time `t`, expiry is applied before that event when:

```text
t >= authorization_time + 604800
```

## Expiry Behavior

- If nothing was captured, status becomes `EXPIRED`.
- If partially captured, the remaining authorization expires and status becomes `PARTIALLY_CAPTURED_EXPIRED`.
- Set:

```text
expired_amount = authorized_amount - captured_amount - voided_amount
```

- Later captures are invalid.
- Refunds and disputes against previously captured funds remain valid.
- Expiry is not an input event. It is derived from timestamps.

## Reporting Time

The function now receives a second argument:

```cpp
vector<string> processEvents(
    const vector<string>& events,
    long long reporting_time
);
```

After processing all input events, apply expiry up to `reporting_time` before generating output.

## Updated Payment Output

```text
PAYMENT,payment_id,merchant_id,currency,status,authorized_amount,captured_amount,voided_amount,expired_amount,refunded_amount,lost_dispute_amount,net_amount
```

---

# Part 8: Merchant Settlement Batches

Generate settlement records showing how much each merchant should receive.

## Settlement Windows

- A settlement day is based on integer UTC time.
- Day number is:

```text
settlement_day = event_time / 86400
```

- Captures increase the settlement balance on their event day.
- Refunds and lost disputes reduce it on their event day.
- Authorization, void, expiry, and dispute-open events do not affect settlement balances.

## Settlement Formula

For each `(merchant_id, currency, settlement_day)`:

```text
gross_capture = sum of valid captures on that day
refund_deduction = sum of valid refunds on that day
dispute_deduction = sum of valid lost disputes on that day
settlement_amount = gross_capture - refund_deduction - dispute_deduction
```

A settlement amount may be negative.

## Settlement Output

After merchant summaries, return settlement records sorted by `settlement_day`, then `merchant_id`, then `currency`:

```text
SETTLEMENT,settlement_day,merchant_id,currency,gross_capture,refund_deduction,dispute_deduction,settlement_amount
```

## Final Output Order

1. `PAYMENT` records sorted by `payment_id`.
2. `ERROR` records sorted by original `input_index`.
3. `MERCHANT` records sorted by `merchant_id`, then `currency`.
4. `SETTLEMENT` records sorted by day, merchant, then currency.

---

# Constraints

```text
1 <= events.size() <= 200000
1 <= event_id.length() <= 64
1 <= payment_id.length() <= 64
1 <= merchant_id.length() <= 64
0 <= event_time <= 10^12
amount is `-` or an integer where -10^15 <= amount <= 10^15
```

Aim for:

```text
Time: O(n log n)
Space: O(n)
```

The sorting requirement makes `O(n log n)` acceptable. Avoid repeatedly scanning all events for a payment.

---

# Comprehensive Practice Dataset

Use this only after completing Parts 1–6.

## Input

```text
C1,100,P100,M1,CREATE,-,HKD
A1,110,P100,M1,AUTHORIZE,10000,HKD
CP2,130,P100,M1,CAPTURE,4000,HKD
CP1,120,P100,M1,CAPTURE,3000,HKD
R1,150,P100,M1,REFUND,2000,HKD
D1,160,P100,M1,DISPUTE_OPEN,1000,HKD
D2,170,P100,M1,DISPUTE_LOST,1000,HKD
C2,200,P200,M1,CREATE,-,HKD
A2,210,P200,M1,AUTHORIZE,5000,HKD
V1,230,P200,M1,VOID,-,HKD
CP3,220,P200,M1,CAPTURE,2000,HKD
C3,300,P300,M2,CREATE,-,USD
A3,310,P300,M2,AUTHORIZE,8000,USD
CP4,320,P300,M2,CAPTURE,8000,USD
R2,330,P300,M2,REFUND,8000,USD
A1,110,P100,M1,AUTHORIZE,12000,HKD
BAD1,90,P999,M9,CAPTURE,500,HKD
BAD2,340,P300,M3,REFUND,100,USD
```

## Expected Output Through Part 6

```text
PAYMENT,P100,M1,HKD,DISPUTE_LOST,10000,7000,2000,1000,4000
PAYMENT,P200,M1,HKD,PARTIALLY_CAPTURED_VOIDED,5000,2000,0,0,2000
PAYMENT,P300,M2,USD,REFUNDED,8000,8000,8000,0,0
ERROR,15,A1,P100,IDEMPOTENCY_CONFLICT
ERROR,16,BAD1,P999,PAYMENT_NOT_FOUND
ERROR,17,BAD2,P300,PAYMENT_METADATA_MISMATCH
MERCHANT,M1,HKD,2,15000,9000,2000,1000,6000
MERCHANT,M2,USD,1,8000,8000,8000,0,0
```

---

# Targeted Test Checklist

## Parsing

- Empty input.
- Maximum 64-bit amounts.
- Unknown event type.
- `-` in a non-monetary event such as `CREATE`.
- `-` where a numeric amount is required.
- Zero-value capture or refund.
- Negative amount represented in the input.

## Deduplication

- Exact duplicate adjacent to the original.
- Exact duplicate far from the original.
- Same `event_id` with a different payment, which is separate under the Part 6 `(event_id, payment_id)` key.
- An exact seven-field duplicate in Parts 1–5.
- Same Part 6 idempotency key with a different amount.
- Conflicting duplicate that appears before sorting.

## Ordering

- Completely reversed input.
- Equal timestamps with valid order.
- Equal timestamps with invalid order.
- Different payments whose events are interleaved.

## State Transitions

- Capture before authorization.
- Second authorization.
- Capture exceeding authorization.
- Capture after void.
- Refund before capture.
- Refund exceeding captured value.
- Second simultaneous dispute.
- Dispute result without an open dispute.

## Aggregation

- One merchant with multiple payments.
- Same merchant with multiple currencies.
- Multiple merchants with the same currency.
- Fully refunded payment.
- Negative daily settlement.

## Performance

- `200000` events for one payment.
- `200000` distinct payments.
- Many duplicates.
- Many events sharing the same timestamp.

---

# Suggested Implementation Milestones

Complete and test each milestone independently:

1. Parse one event string into an `Event` structure.
2. Implement the Part 1 state machine.
3. Add deduplication.
4. Add stable time ordering for Part 2.
5. Add voids and refunds.
6. Add merchant aggregation.
7. Add disputes.
8. Add structured error reporting.
9. Add derived authorization expiry.
10. Add daily settlement aggregation.

Do not start a later milestone until the preceding output matches its test cases.
