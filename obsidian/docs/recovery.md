# Recover and maintain the vault

**Real notes stay blocked until a completed automatic daily backup passes
[recovery checks](../tests/recovery.md), including cleanup.** A manual
restore or offline rehearsal cannot pass. Use only synthetic `vault_trial`.
Get separate approval for paid resources, maintenance, enrollment, access,
cleanup and migration. Freeze production Terraform changes during the drill.
Keep the image pin, protections and release record.

Record approvals, IDs, versions, access, backup age, recovered revision,
both hashes, rollback, UTC start and finish, downtime, potential lost edits
and cleanup evidence privately on encrypted storage outside Git and CI.
Exclude secrets and cookies from arguments, logs and reports.

## Maintenance window

For routine work use [daily checks, upgrades and rollback](maintenance.md).

## Choose the recovery point

Pause writes when the [device trial](../tests/devices.md) converges.

1. Record final note and attachment paths and SHA-256 hashes from a
   verified clean client. Compare both to source. Save the remote ID,
   winning `_rev`, roster, database settings and canonical JSON digest
   of `/vault_trial/_local/obsidian_livesync_sync_parameters` privately.
   Require a populated Security Seed.
2. Keep the offline passphrase, ID recovery code, plugin settings and
   current member passwords separately. Never put decryption material
   on the server.
3. Keep writes paused until that server completes a daily backup taken
   after the recorded revision. Check ID, status, time, architecture and
   disk size. Preserve original and clients. Never rebuild in place.

## Allow only a live ISO

1. On a blank disposable guest rehearse VNC and trusted live ISO boot
   without disk fallback or automounts. Private-only guests cannot rely
   on Cloud Firewall or Rescue. Stop unless isolation is proven.
2. Restore separately in `hel1` on x86 `cx23` with 2 shared vCPUs, 4 GB RAM
   and a 40 GB system disk. Require data and staging space on each guest.
   Use a new dedicated network without peers, services, forwarding,
   gateways or routes.

   `--start-after-create=false --without-ipv4 --without-ipv6 --network <isolated>`

3. Independently confirm ID, power off, no public IPv4 or IPv6, only that
   empty network, zero peers, routes or gateways and verified ISO first.
   **Any mismatch stops power-on.** Otherwise boot only the live ISO via
   VNC with networking disabled. Never boot the installed OS or join the
   copy to the tailnet.

## Transfer only the database

Follow [masking, transfer and verification](recovery-transfer.md) once,
through cleanup. Require the complete stopped tree, pinned SSH, a matching
manifest and a clean receiver with fresh identity. Disconnect both guests.
Leave the copy off.

## Verify before Fetch

These are acceptance criteria for that procedure. Never repeat revocation.
Require a matching seed digest, winning revision and exact roster. A missing
seed must stop a disposable drill. Old passwords and sessions must fail
after restart. A fresh Mac-only Fetch into an empty vault must yield both
files offline with matching SHA-256 hashes.

## Close the drill

On failure stop writes. Preserve independent encrypted copies of every
device including unsynced edits. Reconcile versions, attachments and
deletions manually on a trusted device. Keep conflicts separately. If
no verified recovery point works, seek approval for a new empty database
with fresh keys on a clean service. Use the reconciled copy. Record lost
server history and missing changes. Repeat the drill before migration.

Always stop recovery Serve, revoke temporary grants and node approval,
end sessions and confirm denial. Compare inventory and policy with original
records. Remove only approved drill IDs including guests, IPs, links,
network, firewall, keys and ISO attachments. Verify removal, charges,
unchanged source backups and protections, original access and a fresh
steady plan. Record unresolved resources or failures and block migration.
A pass still requires [source verification and owner approval](migration.md)
before staging.
