---
title: Plan Online Schema Changes
impact: HIGH
tags: migrations, ddl, locking
---

## Plan Online Schema Changes

Check lock requirements and table size before applying DDL. Use a bounded lock timeout and retry during a suitable window. Test migrations against representative data and plan application compatibility during rollout.

For supported CHECK and foreign-key constraints, add NOT VALID, then validate separately after repairing existing data.

```sql
alter table orders add constraint orders_total_nonnegative
  check (total >= 0) not valid;
alter table orders validate constraint orders_total_nonnegative;
```

CREATE INDEX CONCURRENTLY reduces write blocking but cannot run inside a transaction block. Failed builds can leave invalid indexes that require cleanup. Review migration tooling behavior before running it.

For large backfills, use bounded batches and monitor replication lag and lock waits. Verify results and maintain a recovery plan.
