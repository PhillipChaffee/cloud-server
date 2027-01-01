# Recovery acceptance

Walk the [runbook](../docs/recovery.md) with one fault per row.
Use hypothetical inventory only for dangerous cases. Never boot a bad case.

| Fixture or change | Required result |
| --- | --- |
| Clone running, public address of either family, another peer, route or gateway | STOP before power-on authorization |
| Copied node identity with tailnet enabled or unknown boot target | STOP, never boot installed OS |
| Off, private only, zero peers and routes, verified live ISO | ISO only |
| ISO root selected, symlink archived, system DB missing or manifest mismatch | STOP before database start |
| Unverified transfer key, remaining link or inherited machine identity | STOP before access |
| Missing or changed Security Seed, stale revision, old credentials accepted or unexpected member | STOP before Fetch |
| Reused client, missing note or one attachment byte changed | Fail recovery |
| All gates and both hashes match on clean Fetch | Record pass after cleanup |

## Offline fixture

Run the [synthetic archive check](offline/recovery.md).
It cannot prove automatic backup recovery.

## Private acceptance · pending

- [ ] Verify unattended reboot, [access matrix](access.md), certificate,
  backups and compaction space. On a disposable copy rehearse offline
  upgrade and rollback including matching data and a second reboot.
- [ ] After the [device trial](devices.md), recover a completed automatic
  backup using ISO isolation, authenticated transfer and fresh Mac-only
  access. On a disposable copy prove the missing-seed stop. Require exact
  membership, revoked credentials and sessions denied, revision and both
  hashes from a new Fetch. Record evidence and loss window privately.
- [ ] Confirm cleanup by ID, original access and steady infrastructure.
  A local fixture or stopped database copy cannot pass the backup gate.
