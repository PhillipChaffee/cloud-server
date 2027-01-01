# Recover and maintain the vault

**Before migration** prove [automatic daily backup recovery](../tests/recovery.md)
through cleanup on synthetic `vault_trial`. Manual restores and offline
tests never qualify.
Separately approve costs, maintenance, enrollment, access, cleanup and migration.
Freeze production Terraform, image pin, protections and release record.

Encrypt approvals, IDs, versions, access, backup age, recovered revision,
hashes, rollback, UTC start/end, downtime, loss window and cleanup
outside Git/CI. No secrets or cookies in arguments, logs and reports.

## Maintenance window

[Maintain original](maintenance.md). Drill separately.

## Choose the recovery point

1. Freeze writes at [convergence](../tests/devices.md).
   Match clean client to source. Record note and attachment paths and
   SHA-256, remote ID, winning `_rev`, roster, database settings and
   canonical JSON digest of populated Security Seed
   `/vault_trial/_local/obsidian_livesync_sync_parameters`.
2. Separately store passphrase, ID recovery code, plugin settings and
   current passwords offline. Keep keys off server.
3. Await successful daily backup without writes. Verify server ID,
   status, timestamp, architecture and disk size. Preserve original
   and clients. Never rebuild in place.

## Allow only a live ISO

1. Rehearse trusted live ISO via VNC on blank guest without disk fallback
   or automount. Prove isolation independently of Rescue and Cloud Firewall.
2. Restore on separate `hel1` x86 `cx23` (2 shared vCPUs, 4 GB RAM,
   40 GB system disk). Check space for data and staging per guest.
   Use new isolated network without services or forwarding.

   `--start-after-create=false --without-ipv4 --without-ipv6 --network <isolated>`

3. Before power-on independently verify ID, off state, ISO first and
   only that network. Stop on public IPv4/IPv6, peers, routes or gateways.
   Boot verified ISO only via VNC, networking off.
   **Never boot restored OS or join copy to tailnet.**

## Transfer only the database

[Mask and transfer](recovery-transfer.md) the complete stopped tree via
pinned SSH. Match manifest on clean receiver. Detach both. Leave copy off.

## Verify before Fetch

Match seed digest, winning revision and roster. Prove missing-seed refusal
on disposable copy. Revoke once per restored member on receiver only.
Require old password and cookie denial through restart.
Fetch into empty Mac-only vault. Match note and attachment SHA-256 offline.

## Close the drill

On failure freeze writes. Encrypt device copies including unsynced edits
separately. Preserve conflicts. Manually reconcile versions, attachments
and deletions on trusted device. Without usable backup seek approval for
clean service, empty database and fresh keys for reconciled data.
Log losses. Repeat before migration.

Always stop recovery Serve, revoke temporary grants and node approval,
end sessions and verify denial. Compare policy and inventory with originals.
Remove only approved drill IDs including guests, IPs, links, network,
firewall, keys and ISO attachments. Verify removal, charges, unchanged
source backups and protections, original access and fresh steady plan.
Log gaps. On success [verify source and get owner approval](migration.md).
