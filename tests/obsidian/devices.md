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
  and get 401 or 403 on both a design document PUT and an admin-only
  server configuration request. Check both temporary admin credentials
  and an authenticated cookie captured before retirement fail after
  retirement and restart. Require no test passwords in service logs.
- [ ] On the disposable clone only, pause all other writes. As maintenance
  save the exact verified `_security` object. For each authorized member,
  confirm document access, then as that member PUT a **different** valid
  object to `/{db}/_security`. Keep both admin lists empty and set
  `members` to `{"names":[],"roles":["_admin"]}`. Require 401 or 403,
  subject only to the exception below. As maintenance read back the
  original object exactly. Confirm the member can still read the document.
- [ ] As a positive control PUT the **same stricter object** as maintenance.
  Require success, exact readback and 401 or 403 for that member reading
  the previously accessible document. Restore the original object as
  maintenance, verify exact readback and the full roster, and confirm
  member access again before testing another member.
- [ ] For **member PUT of `_security` only** on `3.5.4.2~noble`, accept HTTP
  500 only with reason `no_majority` and matching journal or
  `/var/log/couchdb/couchdb.log` evidence for that same request showing
  `Failed to set security object`, `forbidden` and
  `not a db or server admin`. All readbacks, access checks, positive
  controls and restoration above must also pass. Stop on any unexplained
  500, mutation by a member or missing evidence.
- [ ] On the trial, while phones are still denied, prepare a synthetic
  note with a unique random ASCII marker in the body, a second marker in
  the filename and a third embedded in a realistic multi-megabyte
  attachment. Save SHA-256 hashes of both files outside the vault, e.g.
  `shasum -a 256 -- note.md attachment.bin` with the actual test names.
  Complete Mac enrollment and retirement. Edit as the ordinary Mac member
  and sync a second revision. Save updated hashes and confirm fresh login.
- [ ] Pause writes before compaction. Inspect all available remote bodies
  and revisions privately from the approved Mac without sending markers
  as queries. Enumerate `_changes?style=all_docs&since=0`, fetch each
  leaf with `revs_info=true`, then each available ancestor by revision.
  Include conflicts, deleted records, chunks, IDs and decoded attachments.
- [ ] The changes feed omits local documents. Page through
  `GET /{db}/_local_docs?include_system=true&include_docs=true` with a
  bounded `limit`, increasing `skip` by the rows received until an empty
  page. Verify complete current bodies for every ID, using direct
  `GET /{db}/_local/{id}` when necessary. Explicitly fetch
  `/{db}/_local/obsidian_livesync_sync_parameters` and verify a populated
  Security Seed. Stop if enumeration is incomplete, any body is missing
  or results change during inspection.
- [ ] Search all raw and decoded values above and private copies of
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
