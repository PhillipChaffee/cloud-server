# Migrate one verified Mac copy

Keep trials synthetic. Pass [device tests](../tests/devices.md) and the
[automatic backup restore drill](recovery.md) including cleanup.
Rehearse the [offline fixture](../tests/migration.md).
Follow [deployment gates](deploy.md). Record evidence and pending checks
privately on encrypted storage outside vaults, Git and CI. Protect filenames
and hashes. Stop on errors or uncertainty.

## Freeze and verify the source

1. Freeze edits everywhere, sync outstanding changes to the Mac and close
   all Obsidian clients. In Finder apply **Download Now** and **Keep
   Downloaded** to the whole iCloud vault. Wait for completion. Check
   nested folders for pending downloads and errors. Match the provider
   inventory including hidden files. Resolve gaps and conflicts first.
   Keep the original closed and unchanged in iCloud. Never move or delete it.
2. Check resolved paths against all sync roots, including iCloud Desktop
   and Documents, Dropbox, OneDrive and Syncthing. Check Obsidian Sync and
   plugins too. Only the legacy provider may sync the source. Exclude
   restore, staging and destination folders from sync. Keep old clients
   closed, prevent auto-open and recheck after restarts.
3. Load [manifest functions](../tests/migration.md#manifest-functions)
   in a private, unrecorded Python session. Give `source`, `restored` and
   `copy` distinct absolute local `Path` values without nesting or symlink
   components. Use fresh encrypted destinations. Disconnect the Mac from
   networks and verify it reads every file. Set both flags only after confirming
   complete downloads and exclusive ownership per tree. The walk rejects dataless
   flags, legacy placeholders, links, special files and sibling name
   collisions under case folding or Unicode NFC. Check names against both
   phone filesystems before upload. Resolve collisions in a separately
   reviewed export and restart verification.
4. Save `full` privately outside the vault for rollback. Make an independent
   encrypted backup of the entire source including settings, hidden files
   and attachments.
   Restore to `restored` with separately held recovery material. Compare
   every relative path and SHA-256 hash. Retain the verified backup
   offline. Record source and recovery results and get explicit migration
   approval **before staging**.

```python
ready = dict(downloaded=True, exclusive=True)
full = manifest(source, **ready)
# After the independent restore
compare(full, manifest(restored, **ready), "restore")
```

## Stage without opening

Keep the copy closed and plugins off. Copy to a fresh local folder outside
sync roots. Verify the source before and after copying.

```python
import shutil

compare(full, manifest(source, **ready), "source")
shutil.copytree(source, copy)
compare(full, manifest(copy, **ready), "copy")
compare(full, manifest(source, **ready), "source")
expected = manifest(copy, selected=True, **ready)
```

Privately save and review `expected`, which excludes only the root
`.obsidian/` settings directory. Require every file to be an intended
syncable note or attachment. Check extensions, sizes, filters, hidden
paths and free space per device. Stop on extras until you agree on a
selection. Retain excluded originals in the full backup.

On the verified copy alone, quarantine inherited settings outside the
vault before launch. Start offline with clean settings, Obsidian Sync
off and no competing plugins. Never import trial settings. Recheck
the selected manifest before upload.

## Upload once and prove Fetch

1. Pause trial clients. Repeat [access checks](access.md) on the enrolled
   server with Mac-only access, phones denied and existing sessions closed.
   Repeat [enrollment](enrollment.md) with a new empty `vault_main`,
   `main_` accounts, fresh credentials, passphrase, random ID key, separate
   offline recovery kit and new invitations. Verify encryption, then upload
   only from the Mac copy. Complete membership, admin retirement and denial
   checks before admitting phones. Test with disposable markers. Remove
   only those files after verification. Await convergence before comparing.
   Reserve destructive conflict, revocation and database recreation tests
   for synthetic trials.
2. After convergence, keep edits frozen and pause Mac sync. **Fetch** into
   a fresh empty local vault on the approved Mac with the ordinary Mac
   login and offline kit. Reject remote resets, rebuilds and overwrites.
   Require all chunks downloaded, empty queues and no conflicts. Close
   this vault and leave it inactive. Run
   `compare(expected, manifest(fetch, selected=True, **ready), "Fetch")`
   with `fetch` set to its local path.
3. Complete the approved phone handoff. Fetch separately into empty local
   iOS and Android vaults outside other sync roots. On each, compare every
   selected path and SHA-256 hash with trusted local tools, excluding only
   local settings. Open attachments offline. Keep one active copy per
   device. Resume sync. Exchange a disposable note and attachment both
   ways per phone. Verify edits, paths and hashes across all three devices.
   Reconcile and remove only test files. Compare again after convergence.
4. Freeze general edits until the next scheduled daily backup after
   convergence succeeds. Verify server ID, timestamp, status and rotating
   slots. Record acceptance privately. Keep the original and independent
   backup for rollback.

## Roll back on failure

Pause sync everywhere immediately. Isolate unreachable clients before
reconnecting. Save each device's new and conflicting edits separately
on encrypted storage with paths and hashes. Verify copies before closing
clients. Preserve the remote. Never reset populated databases.

Restore the independent backup to another fresh local folder outside
sync roots. Compare with `full` before opening. Quarantine inherited
settings. Reopen only this verified copy offline on the Mac. Reconcile
saved edits manually under new names. Keep sync off until you understand
the failure and the owner approves another cutover. Leave the iCloud
original closed throughout.
