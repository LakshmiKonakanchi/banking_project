# Entity Relationship Diagram (text form)

```
branches (1) ───< customers (many)
branches (1) ───< accounts (many)

customers (1) ───< accounts (many)
customers (1) ───< kyc_records (many, history over time)
customers (1) ───< digital_banking_logins (many)
customers (1) ───< customer_activity_events (many)

products (1) ───< accounts (many)
products (1) ───< cards (many)
products (1) ───< loans (many)

accounts (1) ───< cards (many)
accounts (1) ───< loans (many)
accounts (1) ───< transactions (many)

cards (1) ───< transactions (many, nullable — many transactions have no card)

loans (1) ───< loan_payments (many)

transactions (1) ───< fraud_flags (0 or 1, sometimes more on re-review)
```

## Grain of each table (important — get this right before writing any Python)

| Table | Grain (one row = ...) |
|---|---|
| `branches` | one physical/digital branch |
| `customers` | one customer (person) |
| `products` | one product SKU in the catalogue |
| `accounts` | one account owned by one customer |
| `cards` | one physical/virtual card linked to one account |
| `loans` | one loan agreement linked to one account |
| `loan_payments` | one scheduled/actual payment event on a loan |
| `transactions` | one financial transaction on one account |
| `fraud_flags` | one fraud investigation/flag on one transaction |
| `kyc_records` | one KYC verification event for a customer (customers can have several over time) |
| `digital_banking_logins` | one login attempt |
| `customer_activity_events` | one customer-generated event (click-stream style) |

## Why this shape

This mirrors a realistic retail-bank core + digital + risk data model at a scale
you can actually reason about (thousands of customers, hundreds of thousands of
transactions) while still containing every join pattern, fan-out, and
one-to-many relationship you'll encounter in real banking data engineering work.
