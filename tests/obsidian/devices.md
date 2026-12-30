# Device acceptance on synthetic data

Use [enrollment](../../docs/obsidian/enrollment.md) and the
[access matrix](access.md). Require owner approval for live tests.
Record pass or failure, versions, timings and hashes privately on encrypted
storage. Keep credentials, cookies, setup links, logs, addresses and test
data out of Git and CI. Halt on missing evidence. These are pending checks.

## Pre-phone checks

- [ ] On a disposable isolated CouchDB 3.5.4 clone test wrong database,
  absent database and wrong namespace. Require refusal without mutation
  for apply, verify and revoke. Require bootstrap to refuse a second run.
  Simulate a wizard recreation on a **disposable empty fixture only**.
  Require verify to fail, then apply and verify to restore exact members,
  empty admin lists and no member roles. Repeat after restore.
- [ ] In the clone use a local test client in the database namespace
  with credentials only in memory. Check unauthenticated and authenticated
  nonmember GET and document PUT return 401 or 403. Confirm the nonmember
  can authenticate at `/_session`. Test an account from the other vault.
  Each member must read, create and update an ordinary synthetic document
  and get 401 or 403 on PUT of the unchanged `_security` and a design
  document. Check both temporary admin credentials and an authenticated
  cookie captured before retirement fail after retirement and restart.
  Require no test passwords in service logs.
- [ ] On the trial, while phones are still denied, prepare a synthetic
  note with a unique random ASCII marker in the body, a second marker in
  the filename and a third embedded in a realistic multi-megabyte
  attachment. Save SHA-256 hashes of both files outside the vault, e.g.
  `shasum -a 256 -- note.md attachment.bin` with the actual test names.
  Complete Mac enrollment and retirement. Edit as the ordinary Mac member
  and sync a second revision. Save updated hashes and confirm fresh login.
- [ ] Before compaction inspect all available remote bodies and revisions
  privately from the approved Mac, without sending markers as queries.
  Enumerate `_changes?style=all_docs&since=0`, fetch each leaf with
  `revs_info=true`, then each available ancestor by revision. Include
  conflicts, deleted records, chunks, local records, document IDs and
  decoded attachments. Search raw and decoded values and private copies of
  CouchDB, bridge, Serve and journal logs covering the trial for all three
  markers, including URL-encoded and base64 forms. Positive controls must
  match the local originals. Require **zero** remote or log matches. Missing
  revisions or logs leave the test incomplete. This checks for leaks and
  cannot prove encryption on its own.

## Phones and reconnect

- [ ] Only after pre-phone checks pass, complete the approved policy
  change and independent encrypted member imports. Fetch into empty
  local vaults. Compare settings and individual logins, then both file
  hashes on each device with a trusted local SHA-256 tool. Open the
  attachment offline on each phone.
- [ ] Put the Mac to sleep. Keep both phones unlocked with the plugin
  active in the foreground. Create a new note and attachment on iOS,
  wait for convergence and compare bytes on Android. Rename the note on
  Android and edit its body. Require the new path and hash on iOS and
  absence of the old path. Delete a separate dummy file on iOS and prove
  deletion on Android. Repeat with sender and receiver reversed.
- [ ] Disconnect both phones after convergence. Make incompatible edits
  to the same note and binary on each. Save all versions outside the
  vault with hashes. Reconnect one at a time and record conflict handling.
  Recover the losing edit from its saved copy under a fresh name and
  reconcile the note manually. Wake the Mac, wait for all queues to drain,
  and compare final names, deletions and SHA-256 hashes across all three.
  Repeat marker checks for the new revisions.
- [ ] Keep a prior authenticated iOS session in memory on the approved
  test client. Revoke iOS per enrollment. Confirm node denial, password
  and prior-cookie denial, including after restart, and continued sync
  on Mac and Android. The local iOS copy remains readable. In the clone,
  revoke the final member too and confirm only `_admin` can read.
- [ ] Re-enroll the approved replacement with a new password and a new
  invitation. Require old password and cookie denial even after the name
  is reused, matching hashes after fresh Fetch and successful two-way
  sync. Recheck both policy families and member-only access. Keep
  migration blocked until an actual backup passes the restore drill.
