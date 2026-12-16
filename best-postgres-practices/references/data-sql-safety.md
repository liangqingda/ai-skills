---
title: Parameterize SQL and Protect Credentials
impact: CRITICAL
tags: security, sql, injection
---

## Parameterize SQL and Protect Credentials

Bind all data values through the database driver's parameter API. Never interpolate untrusted values into SQL. Parameters cannot stand for identifiers or keywords. Use a fixed allowlist or the driver's identifier quoting API for dynamic names and sort directions.

```sql
-- Example parameterized statement (driver supplies $1)
select id from public.users where email = $1;
```

Use least-privilege roles and protected connection credentials. Avoid logging secrets or sensitive parameter values. Configure TLS verification for remote connections.
