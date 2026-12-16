---
title: Choose Transaction Isolation and Retry Safely
impact: HIGH
tags: transactions, isolation, concurrency
---

## Choose Transaction Isolation and Retry Safely

Read Committed gives each statement a fresh snapshot. Read-modify-write sequences can race. Prefer conditional updates with affected-row checks or row locks when enforcing invariants.

```sql
-- Bind a positive amount and account ID. Check that one row was updated.
update accounts
set balance = balance - $1
where id = $2 and balance >= $1;
```

Use Repeatable Read or Serializable when required by the invariant. On SQLSTATE 40001 or 40P01, roll back and retry the whole transaction with bounded backoff. Keep external side effects outside retryable transactions or use an outbox. Keep transactions short.
