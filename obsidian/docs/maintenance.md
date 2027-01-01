# Maintenance window

Follow [approvals and private records](recovery.md). Daily, verify a
completed backup within 24 hours, seven rotating slots and
[trusted TLS with 30 days left](relay-and-certificate.md) or more.
Daily backups may be inconsistent and disappear with the server.
Check space and inodes for concurrent shard and index compaction copies,
growth and upgrade staging. Stop if uncertain.

1. Rehearse upgrade and rollback first on an isolated disposable VM with
   separate synthetic vaults. Repeat with fresh copies on the approved
   original only after rehearsal.
2. Save unsynced edits separately, drain queues and pause all clients.
   [Stop Serve](access.md#publish-and-hand-off), then `bridge.socket`,
   `bridge.service` and `couchdb.service` in order. Verify no database files
   are open. Independently encrypt copies of all `/var/lib/couchdb`,
   CouchDB configuration including overrides and VM arguments, protected
   maintenance files, guard, units, deployment settings and clients.
   Preserve permissions. Verify restore against a file manifest.
   Use secret-bearing configuration only for same-host rollback.
3. Stage old and new Ubuntu packages, kernels, CouchDB, Tailscale and
   clients offline. On a trusted workstation check repository signatures,
   freshness, hashes and dependencies. Require signed release evidence
   or independently reviewed signed bundles for other artifacts. Recheck
   signatures and hashes on receipt. Block guest repository access.
   Review package hooks. Prevent service starts during installation.
   Reject missing dependencies or unexpected removals. Check guard order,
   isolation drop-ins, masks and effective configuration before restart.
4. On failure keep writes closed. Restore matching previous binaries,
   kernel, configuration, stopped data, client versions and copies
   **together**. Never open upgraded files with older binaries. If OS
   rollback is uncertain, recover on a clean matching VM. Verify again.
5. With console recovery ready restore startup and approved Serve mapping.
   Reboot without manual unlock or starts. Verify automatic guard,
   tailscaled, SSH, CouchDB, bridge socket and Serve startup, authenticated
   readiness and namespaces after activation. Repeat the phase's
   [access matrix](../tests/access.md) including both families, TLS,
   relay and denials.
6. On the original, keep accounts and grants unchanged. Never run the
   restore VM's revocation or enrollment steps here. Verify the Security
   Seed digest, exact roster and winning revision against saved evidence.
   Use the existing Mac member and offline kit for a clean Fetch into
   an empty vault. Require all chunks and both offline file hashes to
   match. Only then resume writers one at a time. Check the next daily
   backup.
