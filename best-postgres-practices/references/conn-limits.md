---
title: Set Appropriate Connection Limits
impact: CRITICAL
tags: connections, memory, pooling
---

## Set Appropriate Connection Limits

Budget connections across all application replicas, pools, jobs and administrative access. Reserve capacity for maintenance. Measure concurrency and latency under representative load before changing limits.

There is no reliable fixed memory cost per connection. work_mem is a per-operation budget and multiple plan nodes, workers and sessions can consume it concurrently. Account for shared buffers, maintenance and other processes. Avoid applying global settings without capacity testing.

```sql
show max_connections;
show work_mem;
select state, count(*) from pg_stat_activity group by state;
```

Use a bounded pool where appropriate. Check pool mode, driver compatibility and queueing behavior.

Reference: [Resource consumption](https://www.postgresql.org/docs/current/runtime-config-resource.html)
