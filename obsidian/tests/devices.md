# Device acceptance on synthetic data

Pending owner approval. Follow [enrollment](../docs/enrollment.md) and
[access](access.md). Encrypt evidence, versions, times and hashes outside
Git/CI. Stop on gaps.

## Pre-phone checks

Account checks require an isolated disposable CouchDB 3.5.4 clone.
Expect 401/403 for denial.

1. Reject repeat bootstrap. Wrong namespace or wrong/missing database
   must fail apply, verify and revoke unchanged. Recreate empty fixture
   via wizard. Require verify failure. Apply and verify exact roleless
   roster and empty admin lists. Repeat after restore.
2. Keep credentials in database namespace client memory. Deny anonymous
   and nonmember GET and document PUT. Identify nonmembers (including other
   vault user) at `/_session`. Allow member reads, creates and updates.
   Deny design PUT and admin configuration. Deny retired admin password
   and cookie through restart. Require password-free logs.
3. Pause other writes. As maintenance save verified `_security`.
   Between successful reads deny each member PUT to `/{db}/_security`
   with empty admin lists and `members` set to
   `{"names":[],"roles":["_admin"]}`. Confirm unchanged as maintenance.
   Only here on `3.5.4.2~noble` accept 500 `no_majority` with matching
   journal or `/var/log/couchdb/couchdb.log` evidence of
   `Failed to set security object`, `forbidden` and `not a db or server admin`.
   Stop on unexplained 500 or mutation.
4. As maintenance repeat each PUT. Require success, exact readback and
   denied member read. Restore original. Verify exact readback, roster
   and access before next member.

For leak checks on the deployed synthetic trial keep phones denied.

1. Use distinct random ASCII markers in note body, filename and
   multi-megabyte attachment. Save `shasum -a 256 -- note.md attachment.bin`
   hashes outside vault using actual names. After admin retirement sync
   second revision as Mac member. Update hashes. Retest login.
2. Before compaction pause writes. Inspect privately on approved Mac.
   Never query with markers. Enumerate `_changes?style=all_docs&since=0`.
   Fetch every leaf with `revs_info=true` and available ancestors by revision
   including conflicts, deletions, chunks, IDs and decoded attachments.
3. Page `GET /{db}/_local_docs?include_system=true&include_docs=true`
   with bounded `limit`. Increase `skip` by rows received until empty.
   Check current bodies via `GET /{db}/_local/{id}` as needed. Fetch
   `/{db}/_local/obsidian_livesync_sync_parameters`. Require populated Security
   Seed. Stop on changes.
4. Search raw and decoded values and CouchDB, bridge, Serve and journal
   logs for markers including URL-encoded and base64 forms. Require local
   hits, none remotely or in logs. Stop on missing logs or revisions.
   Absence cannot prove encryption.

## Phones and reconnect

1. Pass [phone setup](../docs/enrollment.md#phone-setup).
   Check settings, distinct logins and both hashes per device using trusted
   local SHA-256. Open attachments offline on both phones.
2. Sleep Mac. Keep phones unlocked with plugin foregrounded. Sync iOS note
   and attachment. Compare Android bytes. Rename and edit body on Android.
   Check iOS hash, new path and old path absence. Delete iOS dummy.
   Verify Android deletion. Reverse roles.
3. Disconnect synced phones. Edit same note and binary differently. Save
   versions and hashes outside vault. Reconnect individually. Record conflicts.
   Restore losing copy under new name. Merge note manually. Wake Mac,
   drain queues and compare names, deletions and hashes across devices.
   Retest revisions for leaks.
4. [Revoke iOS and test replacement](../docs/replace-device.md).
   Check node, password and cookie denial through restart and name reuse,
   Mac and Android sync and readable iOS copy. On clone revoke last member.
   Require `_admin`-only reads.
5. Block migration until automatic backup restore passes.
