# Enroll one encrypted vault

Get approval. Pass [Mac-only checks](access.md). Keep `vault_trial` synthetic
through restore. After migration approval restart Mac-only with fresh
`vault_main`, credentials, keys and invitations.

## Local account commands

Use private interactive `vaultops` SSH with healthy isolated CouchDB.
Disable recording, tracing, clipboard history and input logs.
No pipelines, concurrent setup or restore.

```bash
vault_members() {
  local pid
  pid=$(systemctl show -p MainPID --value couchdb.service) || return 1
  [[ $pid =~ ^[0-9]+$ && $pid -gt 1 ]] || return 1
  sudo -n nsenter --target "$pid" --net -- /usr/bin/python3 -I /opt/vault/db/members.py "$@"
}
```

Pass **only database and action**. Enter devices when prompted.
Verify isolation before maintenance password access. Use hidden prompts.
Generate unique random 32-character alphanumeric passwords for accounts,
encryption and invitations in a password manager.

Use `trial_bootstrap` and roleless `trial_mac`, `trial_ios`, `trial_android`.
Substitute `vault_main` and `main_` throughout live use.

Require exit 0 and `Membership checks passed.` Otherwise pause clients,
stop Serve, deny phones and inspect partial changes privately on guest.
Even after wizard failure or missing database retire admin and check
cookies without recreation. Keep closed and escalate to owner if unresolved.
Never drop databases or reset clients to retry.

## Mac only

1. Pause clients. For unused names only, `vault_members vault_trial bootstrap`
   creates an empty database, verifies zero documents and admin-only
   membership, then creates a temporary server admin.
2. Install Self-hosted LiveSync 1.0.59 outside sync roots. Run the [wizard](https://github.com/vrtmrz/obsidian-livesync/blob/1.0.59/docs/quick_setup.md)
   only here while paused, never on restored or populated databases.
   Use verified `https://<sync_fqdn>`, database and temporary admin.
   Never export admin settings.
   Recreate only this verified empty remote. Stop on server configuration
   attempts or early uploads.
3. **Before upload** enable E2EE V2, path and property obfuscation, internal
   property encryption and random ID key. Disable plaintext acceptance,
   on-demand chunks, hidden files and customization sync. Verify and save
   separate passphrase and ID recovery code offline. Recheck settings,
   upload, converge and pause. IDs, sizes, timing and revisions remain visible.
4. Run `vault_members vault_trial apply`. Enter `mac ios android` at Devices,
   then passwords in order. It creates missing users, authenticates others
   unchanged, sets and checks exact `_security`, anonymous denial and logins.
   Omission cannot revoke. Repeat after wizard recreation before
   reconnecting. [Restore Mac only](recovery-transfer.md#verify-before-fetch).
5. Prove `trial_mac` sync. Run `vault_members vault_trial retire` with
   prompted admin password. Verify session creation, admin removal and
   password/cookie denial for identity and database. Clear admin credentials.
   Run `vault_members vault_trial verify` with step 4 prompts.
   Require fresh member sync and [pre-phone checks](../tests/devices.md).

## Phone setup

1. Pause Mac sync. Use each phone's own login.
   Verify endpoint, database, login, encryption and paths. Encrypt setup URI
   locally in plugin with unique password. Restore Mac login before sync.
2. Pass [access checks and approvals](access.md).
   Deliver URI and password separately over protected channels. Exclude
   Mac/admin credentials, cloud clipboards, online QR generators, screenshots
   and synced messages. Protect links until rotation. Exposed keys require
   a fresh encrypted vault and keys.
3. Import into empty phone vaults with matching plugin. Verify login, Mac
   paths, encryption and full chunk downloads. **Fetch** only. Reject
   overwrite or rebuild. Discard links, clear clipboards and pass
   [device tests](../tests/devices.md).

## Remove or replace one device

[Deny the old node first](replace-device.md).
