# Device acceptance on synthetic data

Pending. Get owner approval for live checks. Follow
[enrollment](../docs/enrollment.md) and the [access matrix](access.md).
Record outcomes, versions, timings and hashes privately on encrypted
storage. Keep credentials, cookies, setup links, logs, addresses and data
out of Git and CI. Stop on missing evidence.

## Pre-phone checks

Use a disposable isolated CouchDB 3.5.4 clone for these account checks.

- [ ] Try apply, verify and revoke with a wrong database, absent database
  and wrong namespace. Require refusal without mutation. Reject repeat
  bootstrap. Simulate wizard recreation **only on a disposable empty
  fixture**. Require verify to fail. Apply then verify exact members,
  empty admin lists and no member roles. Repeat after restore.
- [ ] In the database namespace keep local client credentials in memory.
  Require 401 or 403 for anonymous and authenticated nonmember GET and
  document PUT. Confirm nonmember login at `/_session`. Include a user
  from the other vault. Each member must read, create and update synthetic
  documents but get 401 or 403 on design document PUT and admin-only
  server configuration requests. Require temporary admin credentials and
  a prior authenticated cookie to fail after retirement and restart.
  Check service logs for passwords. Require none.
- [ ] Pause all other writes. As maintenance save verified `_security`.
  For each member confirm document access. As that member PUT a different
  valid object to `/{db}/_security` with empty admin lists and
  `members` set to `{"names":[],"roles":["_admin"]}`. Require 401 or
  403 except below. As maintenance confirm exact original readback.
  Verify the member can still read the document.
- [ ] As maintenance PUT the same stricter object. Require success, exact
  readback and 401 or 403 on that member's document read. As maintenance
  restore the original. Verify exact readback, full roster and member
  access before continuing to the next member.
- [ ] Only for **member PUT of `_security`** on `3.5.4.2~noble`,
  allow 500 with `no_majority` if that request's journal or
  `/var/log/couchdb/couchdb.log` shows `Failed to set security object`,
  `forbidden` and `not a db or server admin`. Require all readbacks,
  access checks, positive controls and restoration. Stop on unexplained
  500, member mutation or missing evidence.

On the trial keep phones denied through the following leak checks.

- [ ] Use distinct random ASCII markers in the note body, filename and
  realistic multi-megabyte attachment. Save SHA-256 hashes outside the
  vault with `shasum -a 256 -- note.md attachment.bin` using actual names.
  Complete Mac enrollment and admin retirement. Edit and sync a second
  revision as the Mac member. Update hashes and confirm fresh login.
- [ ] Before compaction pause writes. Privately inspect all remote bodies
  and revisions from the approved Mac. Never query with markers.
  Enumerate `_changes?style=all_docs&since=0`. Fetch every leaf with
  `revs_info=true` and each available ancestor by revision. Include
  conflicts, deletions, chunks, IDs and decoded attachments.
- [ ] The feed omits local documents. Page through
  `GET /{db}/_local_docs?include_system=true&include_docs=true` with
  bounded `limit`. Advance `skip` by rows received until an empty page.
  Verify every current body via `GET /{db}/_local/{id}` as needed.
  Fetch `/{db}/_local/obsidian_livesync_sync_parameters` explicitly.
  Require a populated Security Seed. Stop on gaps or changing results.
- [ ] Search all raw and decoded values and private CouchDB, bridge,
  Serve and journal logs for all three markers, including URL-encoded
  and base64 forms. Require local originals to match and **zero** remote
  or log matches. Missing revisions or logs leave checks incomplete.
  Absence alone cannot prove encryption.

## Phones and reconnect

- [ ] After all checks pass, complete the approved policy change and
  independent encrypted member imports. Fetch into empty local vaults.
  Compare settings, individual logins and both hashes per device with
  trusted local SHA-256 tools. Open the attachment offline on both phones.
- [ ] Sleep the Mac. Keep both phones unlocked with the plugin in the
  foreground. Create a note and attachment on iOS. After convergence,
  compare bytes on Android. Rename and edit the note body on Android.
  Verify new path and hash and old path absence on iOS. Delete a separate
  dummy file on iOS. Verify deletion on Android. Repeat in reverse.
- [ ] After convergence disconnect both phones. Edit the same note and
  binary incompatibly on each. Save all versions outside the vault with
  hashes. Reconnect individually. Record conflict handling. Restore
  the losing edit under a fresh name and reconcile the note manually.
  Wake the Mac, drain all queues and compare names, deletions and SHA-256
  hashes across all three. Repeat marker checks on new revisions.
- [ ] Keep a prior iOS session in approved client memory.
  [Revoke iOS](../docs/replace-device.md). Verify node, password and
  cookie denial even after restart. Confirm Mac and Android still sync.
  The local iOS copy stays readable. On the clone revoke the last member
  too. Require only `_admin` to retain read access.
- [ ] Re-enroll the approved replacement with a fresh password and
  invitation. Verify old password and cookie denial after name reuse,
  matching hashes after fresh Fetch, two-way sync, both policy families
  and member-only access. Block migration until a completed automatic
  backup passes the restore drill.
