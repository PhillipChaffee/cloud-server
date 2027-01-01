# Remove or replace a lost or retired device

Deny the Tailscale node first. Withdraw approval, remove only its two
source aliases from vault grants and end existing connections. Set policy
tests for both addresses to deny every vault port.
[Verify denial](../tests/access.md) over IPv4 and IPv6 and confirm
remaining access. Preserve unsynced edits if safe. For a lost
Mac use trusted console recovery and a separately approved replacement
admin path. Never grant a phone SSH.

## Revoke access

Get owner approval. Keep trials synthetic. For live accounts replace
`vault_trial` and `trial_` with `vault_main` and `main_`. If a password
is missing, isolate node and service until the owner recovers locally.

Require healthy, isolated CouchDB and no concurrent setup or restore.
Use the [private account terminal](enrollment.md#local-account-commands)
as `vaultops`. Enter passwords only at hidden prompts.
Require exit 0 and `Membership checks passed.` each time. On failure,
pause clients, stop Serve and keep access closed. Never reset the
client or drop the database.

1. Keep a valid old session in trusted client memory. Run
   `vault_members vault_trial revoke`. Enter one device (e.g. `ios`)
   and its current password. Omission from `apply` cannot revoke.
   The tool opens a session, removes membership,
   verifies policy, deletes the user and checks denial.
2. Require both old password and cookie to fail authentication or appear
   anonymous at `/_session`. Both must get database 401 or 403.
3. Run `vault_members vault_trial verify` with remaining members
   (e.g. `mac android`) and current passwords. If none remain, instead
   confirm `_admin` is the sole member role.

## Enroll an approved replacement

Old copies and keys remain readable. For exposed keys migrate to a new
encrypted remote with fresh keys before sharing further sensitive data.

1. Run `vault_members vault_trial apply` then `vault_members vault_trial verify`
   with all approved devices in `mac ios android` order. Generate and
   privately store a new random 32-character alphanumeric password
   for the replacement. Keep all others.
2. [Verify both address families](access.md). Phones get HTTPS only.
   For a phone, pause Mac sync, substitute only the phone login, make
   a [fresh encrypted invitation](enrollment.md#phone-setup) and restore
   the Mac login. Deliver the unique password separately. Never share
   Mac or admin credentials. For a Mac, use its member login and offline kit.
3. **Fetch** into an empty local vault. Reject remote resets and rebuilds.
   Recheck password and cookie denial after restart and name reuse.
   Verify member-only access, hashes and two-way sync. Run
   [device drills](../tests/devices.md#phones-and-reconnect) on synthetic
   data only.
