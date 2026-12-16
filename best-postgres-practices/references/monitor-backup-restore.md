---
title: Verify Backup and Recovery
impact: HIGH
tags: backup, restore, recovery
---

## Verify Backup and Recovery

Define recovery point and recovery time objectives. Choose logical dumps for portable object-level recovery and physical backups plus WAL archiving for point-in-time recovery where needed.

Keep backups encrypted, access-controlled and separate from the primary system. Monitor backup completion and WAL retention. Regularly restore into an isolated environment and verify data and application behavior. A successful backup job alone does not prove recoverability.

```sh
pg_dump -Fc --file=database.dump database_name
pg_restore --list database.dump
```

Listing an archive is only a preliminary check. Restore into a disposable database for a full test. Logical dumps do not include cluster-wide roles and do not provide PITR.

Reference: [Backup and restore](https://www.postgresql.org/docs/current/backup.html)
