# Migrate one verified Mac copy

Pass [deployment](deploy.md), [sync](../tests/devices.md),
[rehearsal](../tests/migration.md) and [daily restore and cleanup](recovery.md).
Encrypt evidence, gaps, names and hashes outside vaults and Git/CI.
Stop on doubt or pending downloads.

## Freeze and verify the source

1. Freeze edits, sync to Mac and close clients. In Finder **Download Now**
   and **Keep Downloaded** throughout. Match iCloud inventory including
   hidden and nested files. Resolve gaps, errors and conflicts. Preserve
   original. Keep auto-open disabled through restarts.
2. Exclude all sync roots except legacy source sync. Check resolved paths
   against iCloud Desktop and Documents, Dropbox, OneDrive, Syncthing,
   Obsidian Sync and plugins.
3. Load [checks](../tests/migration.md#manifest-functions) in private
   unrecorded Python. Use disjoint absolute local `Path` objects
   `source`, `restored`, `copy` and fresh encrypted targets. Disconnect Mac.
   Set flags only after verifying full readable downloads and exclusive
   ownership. Reject placeholders, dataless files, links and special files.
   Check names on both phones. Resolve case/NFC collisions in separately
   reviewed export and reverify before upload.
4. Store `full` privately outside vault. Make an independent encrypted
   backup. Restore with separate keys. Match every path and SHA-256. Keep
   backup offline. Log proof. Get migration approval before staging.

```python
ready = dict(downloaded=True, exclusive=True)
full = manifest(source, **ready)
# After the independent restore
compare(full, manifest(restored, **ready), "restore")
```

## Stage without opening

Disable plugins.

```python
import shutil

compare(full, manifest(source, **ready), "source")
shutil.copytree(source, copy)
compare(full, manifest(copy, **ready), "copy")
compare(full, manifest(source, **ready), "source")
expected = manifest(copy, selected=True, **ready)
```

Privately review and save `expected`. Exclude only root `.obsidian/`.
Back it up and quarantine outside copy. Require agreed notes and attachments.
Check extensions, sizes, filters, hidden paths and device space.
Start offline without trial settings, Obsidian Sync or competing plugins.
Recheck manifest before upload.

## Upload once and prove Fetch

1. Pause trials, close sessions and recheck [Mac-only access](access.md).
   [Enroll](enrollment.md) empty `vault_main` with fresh credentials,
   passphrase, random ID key, invitations and offline kit. Verify encryption
   before Mac-only upload, membership and admin retirement/denial before
   phones. Verify and remove only test markers. Reserve conflict, revocation
   and recreation drills for trials.
2. At convergence pause sync with edits frozen. On approved Mac **Fetch**
   into empty local `fetch` with Mac login and offline kit. Reject resets,
   rebuilds and overwrites. Require all chunks, drained queues and no
   conflicts. Close and leave inactive.
   Run `compare(expected, manifest(fetch, selected=True, **ready), "Fetch")`.
3. After approved handoff Fetch into empty local iOS and Android vaults
   outside sync roots. Match selected paths and SHA-256 on both with
   trusted local tools. Open attachments offline. Resume one copy per device.
   Exchange test note and attachment both ways per phone. Match edits,
   paths and hashes across devices. Reconcile, remove only tests and
   compare after sync.
4. Before edits verify next scheduled daily backup, server ID,
   time, success and rotation. Log privately. Retain original and backup.

## Roll back on failure

Pause all sync. Isolate unreachable clients before reconnection.
Separately encrypt new and conflicting edits per device with paths and
hashes. Verify before closing. Preserve remote and closed original.
Never reset populated databases.

Restore backup to fresh unsynced local folder. Match `full`, quarantine
settings. Open only verified copy offline on Mac. Manually reconcile
edits under new names. Diagnose and get owner approval before sync.
