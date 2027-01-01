# Maintenance window

**Original host** (post-upgrade steps 5–7). Stop on doubt.
Never revoke, re-enroll or change accounts or grants.
Daily check seven rotating slots, successful backup within 24h,
[trusted TLS ≥30 days](relay-and-certificate.md), space and inodes for
growth, staging and concurrent shard/index compaction. Backups can
be inconsistent or disappear with the server.
Rehearse upgrade and offline rollback on isolated disposable VM
with synthetic vaults. Use fresh copies after [approval and logging](recovery.md).

1. Save unsynced edits separately, drain queues, pause clients.
   [Stop Serve](access.md#publish-and-hand-off), then `bridge.socket`,
   `bridge.service`, `couchdb.service`. Verify database files closed.
2. Independently back up `/var/lib/couchdb`, CouchDB settings,
   overrides, VM arguments, protected maintenance files, guard, units,
   deployment and clients. Encrypt, preserve permissions, verify restore by
   manifest. Restore secrets on same host only.
3. Stage old and new Ubuntu packages, kernels, CouchDB, Tailscale and
   clients offline. On trusted workstation check dependencies, freshness,
   hashes and signatures on repositories, releases or independently
   reviewed bundles. Recheck hashes and signatures on receipt.
4. Review hooks. Block guest repositories and service starts.
   Reject missing dependencies or unexpected removals. Verify guard order,
   isolation drop-ins, masks and effective settings.
5. On failure block writes. Restore matched binaries, kernel, settings,
   stopped data, client versions and copies together offline. Never open
   upgraded files with older binaries. If unsure use clean matching VM. Retest.
6. Prepare console recovery. Restore startup and approved Serve.
   Verify unattended reboot starts guard, tailscaled, SSH, CouchDB,
   bridge socket and Serve. Check authenticated readiness, isolation
   and [dual-stack access](../tests/access.md).
7. Match original Security Seed digest, roster and winning revision.
   Fetch all chunks into empty vault with existing Mac login and offline kit.
   Match note and attachment hashes offline. Resume writers individually.
   Verify next daily backup.
