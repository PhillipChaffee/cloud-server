# Remove or replace a lost or retired device

Withdraw old Tailscale node approval first. Remove its two vault grant
aliases. Close sessions. Set policy tests to deny both IPs on all vault ports.
[Check drops and survivors](../tests/access.md). Save unsynced edits if safe.
Lost Mac requires trusted console recovery and separately approved admin
access. Never grant phone SSH.

## Revoke access

Get owner approval. Follow [account rules](enrollment.md) for live names
and failures. Without password isolate node and service for owner recovery.

1. Keep a valid session in trusted client memory.
   Run `vault_members vault_trial revoke`. When prompted enter the lost
   device (`mac`, `ios` or `android`), then its password. Check session creation,
   membership removal, policy and user deletion. Omitting devices cannot revoke.
2. Check old password and cookie separately. Require rejection or anonymity
   at `/_session` and database 401/403.
3. Run `vault_members vault_trial verify`. Enter remaining devices when prompted
   (e.g. `mac android`), then passwords. With none skip verify and confirm
   only `_admin` remains.

## Enroll an approved replacement

Old copies remain readable. Exposed keys require a new encrypted remote
with fresh keys before sharing sensitive data.

1. Save a fresh random password for the replacement only.
   Run `vault_members vault_trial apply` then
   `vault_members vault_trial verify`.
   Enter approved devices in `mac ios android` order at each Devices prompt.
2. [Verify both families](access.md). Phones get HTTPS only.
   Use [phone setup](enrollment.md#phone-setup) with a fresh phone-only link.
   Send its password separately. Never share Mac/admin logins.
   For Mac use member login and offline kit.
3. **Fetch** into an empty vault. Reject resets and rebuilds. Repeat both
   credential denials after restart and name reuse. Check member-only
   access, hashes and two-way sync. Run only [synthetic drills](../tests/devices.md).
