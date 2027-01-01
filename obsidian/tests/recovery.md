# Recovery acceptance

[Test](../docs/recovery.md) faults individually on paper. Never boot restored OS.

- Stop before boot on running guest, public IPv4/IPv6, peer, route,
  gateway, unknown target or active copied tailnet identity.
- Block database on ISO root, symlink, missing system DB or manifest drift.
- Deny access on unverified key, remaining link or inherited identity.
- Block Fetch on absent/changed seed, stale revision, old login or extra member.
- Reject reused clients, missing notes or changed attachments.

## Offline fixture

[Archive tests](offline/recovery.md), manual restores and stopped copies never qualify.

## Private acceptance · pending

Pass [maintenance](../docs/maintenance.md), offline disposable rollback, second
unattended reboot and [access](access.md). After [sync](devices.md)
prove daily backup recovery through fresh Mac-only Fetch. Test missing-seed
refusal separately on disposable copy. Privately log loss window,
revocations, roster, revision and both hashes. Verify cleanup by ID,
original access and steady plan.
