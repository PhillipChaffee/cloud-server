# Migrate one verified Mac copy

Keep personal data out of the trial. First pass the synthetic
[device tests](../../tests/obsidian/devices.md) and the
[automatic backup restore drill](recovery.md), including cleanup.
Rehearse the [offline fixture](../../tests/obsidian/migration.md).
Follow the [deployment gates](deploy.md). Record evidence and pending
checks privately on encrypted storage outside every vault, Git and CI.
Treat filenames and hashes as private. Stop on any error or uncertainty.

## Freeze and verify the source

1. Pause edits on every device, bring all outstanding changes home and
   close Obsidian everywhere. In Finder request Download Now and Keep
   Downloaded for the entire iCloud vault. Wait for all transfers to
   finish. Inspect nested folders for pending downloads and errors.
   Compare against the provider inventory, including hidden files.
   Resolve missing files and conflicts before proceeding. Leave the
   original closed and unchanged. Never move or delete it from iCloud.
2. Check the actual resolved folders against iCloud, including Desktop
   and Documents, Dropbox, OneDrive, Syncthing and other sync roots.
   Only the legacy provider may manage the original. Require no sync
   engine on the restore, staging or destination folders. Check Obsidian
   Sync and plugin configuration too. Keep old clients closed and prevent
   automatic opening. Recheck after restarts.
3. Use the [manifest functions](../../tests/obsidian/migration.md#manifest-functions)
   in a private, unrecorded Python session. Assign `source`, `restored`
   and `copy` to distinct absolute local `Path` objects with no symlink
   components or nesting. Use fresh destinations on encrypted storage.
   Confirm the Mac can read every file with networking disconnected.
   Set the two evidence flags below only after verifying complete
   downloads and exclusive ownership for each tree. The walk also
   rejects dataless flags, legacy placeholders, links, special files
   and sibling names that collide under case folding or Unicode NFC.
   Check names against each phone filesystem before upload. Resolve
   collisions in a separately reviewed export and restart verification.
4. Capture `full` below. Save this mapping privately outside the vault
   for rollback. Make an independent encrypted backup of the
   entire source, including settings, hidden files and attachments.
   Restore from that backup with its separately held recovery material
   to `restored`. Compare every relative file path and SHA-256 digest.
   Retain the verified backup offline. Record source and recovery
   results and obtain explicit migration approval **before** staging.

```python
ready = dict(downloaded=True, exclusive=True)
full = manifest(source, **ready)
# After the independent restore
compare(full, manifest(restored, **ready), "restore")
```

## Stage without opening

Use a fresh local destination outside every synced folder. Recheck the
source before and after copying. Do this before opening the copy or
enabling any plugin.

```python
import shutil

compare(full, manifest(source, **ready), "source")
shutil.copytree(source, copy)
compare(full, manifest(copy, **ready), "copy")
compare(full, manifest(source, **ready), "source")
expected = manifest(copy, selected=True, **ready)
```

Save and review the `expected` inventory privately. This comparison
excludes only the local root `.obsidian/` settings directory. Require
every remaining file to be an intended syncable note or attachment.
Check extensions, sizes, filters, hidden paths and available space on
each device. If anything else remains, stop and agree on a selection
before proceeding. Preserve excluded originals in the full backup.
On the verified copy only, quarantine inherited settings outside the
vault before first launch. Start offline with clean local settings,
Obsidian Sync off and no competing plugins. Check the selected manifest
again before the first upload. Never import trial settings.

## Upload once and prove Fetch

1. Pause trial clients. Repeat the [access checks](access.md) on the
   enrolled server, returning to Mac-only access with both phones
   denied and existing sessions closed. Repeat [enrollment](enrollment.md)
   using only a brand-new empty `vault_main`, `main_` accounts, fresh
   credentials, passphrase, random ID key, separate offline recovery
   kit and new invitations. Verify encryption before uploading from
   the Mac copy alone. Complete membership, administrator retirement
   and denial checks before phone access. Use disposable marker files
   for checks, remove only those files after verification and wait for
   convergence before comparison. Keep destructive conflict, revocation
   and database recreation exercises confined to synthetic trials.
2. With edits frozen and Mac replication paused after convergence,
   prove a clean **Fetch** into a fresh empty local vault on the approved
   Mac using the ordinary Mac login and offline kit. Reject remote
   reset, rebuild or overwrite prompts. Require all chunks downloaded,
   empty queues and no conflicts. Close the verification vault and
   run `compare(expected, manifest(fetch, selected=True, **ready), "Fetch")`
   with `fetch` set to its local path. Keep this verifier inactive.
3. Complete the approved phone handoff. Fetch separately into empty
   local iOS and Android vaults outside other sync engines. Compare the
   same full selected inventory on each using a trusted local path and
   SHA-256 tool, excluding only local settings. Open attachments offline.
   Keep exactly one active copy per device. Resume replication and
   exchange a disposable note and attachment in both directions on
   each phone, verifying edits, paths and hashes on both peers and
   the Mac. Reconcile and remove only the test files, then repeat
   comparisons after convergence.
4. Keep general edits paused until the next scheduled daily backup
   taken after convergence completes successfully. Verify the server
   ID, timestamp, status and rotating slots. Record acceptance privately
   and retain the original and independent backup for rollback.

## Roll back on failure

Pause sync on every device immediately. Isolate unreachable clients
before reconnecting them. Preserve new and conflicting edits from each
device separately on encrypted storage with paths and hashes. Verify
those copies before closing clients. Keep the remote intact and never
reset a populated database. Restore the independent backup into another
fresh local folder outside sync roots and compare against `full` before
opening. Quarantine inherited settings there and reopen that verified
copy offline on the Mac only. Reconcile preserved edits manually under
fresh names. Keep sync off until the failure is understood and the owner
approves a new cutover. Leave the iCloud original closed throughout.
