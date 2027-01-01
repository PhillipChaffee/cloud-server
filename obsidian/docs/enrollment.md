# Enroll one encrypted vault

Require separate approval and [verified Mac-only access](access.md) with
trusted HTTPS, pinned SSH and both phones denied. Use verified MagicDNS
`sync_fqdn` verbatim in `https://<sync_fqdn>` on the Mac.
Use synthetic `vault_trial` through restore. After successful restore
and migration approval, restart Mac-only with new `vault_main`, credentials,
keys and invitations. Never run wizards on populated or restored databases.

## Local account commands

Require healthy isolated CouchDB and no concurrent setup or restore.
Disable recording, tracing, clipboard history and input logging. Use a
private interactive SSH terminal as `vaultops` on the guest. Never use
pipelines or command-line secrets.

```bash
vault_members() {
  local pid
  pid=$(systemctl show -p MainPID --value couchdb.service) || return 1
  [[ $pid =~ ^[0-9]+$ && $pid -gt 1 ]] || return 1
  sudo -n nsenter --target "$pid" --net -- /usr/bin/python3 -I /opt/vault/db/members.py "$@"
}
```

Keep the maintenance account local. The tool checks loopback isolation
before reading its protected password. Privately generate distinct random
32-character alphanumeric passwords. Store them in a secure password
manager for verification and revocation. Use hidden prompts only.

`vault_trial` uses `trial_bootstrap`, `trial_mac`, `trial_ios` and
`trial_android`. For `vault_main` use the `main_` prefix. Members have
no roles. Use separate passwords for encryption and each invitation.

Require exit 0 and `Membership checks passed.` every time. On failure,
pause clients, stop Serve and deny phones. Inspect partial account and
membership changes locally without printing secrets. Retire remaining
trial admins with `vault_members vault_trial retire` even if the database
is missing after wizard failure. Substitute `vault_main` for main. Retirement checks
the cookie separately without recreating databases. Escalate unresolved
failures to the owner with service closed. Never drop databases or reset
clients to retry.

## Mac only

1. Confirm an unused database name and no valuable remote data. Pause other
   clients. Only `vault_members vault_trial bootstrap` creates a database.
   It refuses existing databases, limits membership to admins, confirms
   zero documents and creates a temporary **server admin**. Minimize
   its lifetime.
2. Install Self-hosted LiveSync 1.0.59 in a local Mac vault outside other
   sync roots. Keep replication paused. On this Mac alone run the
   [setup wizard](https://github.com/vrtmrz/obsidian-livesync/blob/1.0.59/docs/quick_setup.md)
   with the verified HTTPS endpoint, exact database and temporary login.
   Never export admin settings. Allow recreation only of this verified
   new empty remote. Stop on attempted server configuration changes or
   uploads before the following checks.
3. **Before first upload** enable E2EE V2, path and property obfuscation,
   internal property encryption and a random ID key. Disable plaintext
   acceptance, on-demand chunks, hidden files and customization sync.
   Privately verify and store the distinct vault passphrase and ID recovery
   code offline. Recheck settings, upload, await convergence and pause.
   The server sees IDs, sizes, timing and revisions.
4. Run `vault_members vault_trial apply` with **all** devices
   (`mac ios android`), then passwords in order. Omission cannot revoke.
   It creates missing users, authenticates existing users without password
   changes, writes and reads back exact `_security`, tests anonymous denial
   and checks each login. Repeat after wizard recreation before reconnecting.
   [Restored receivers stay Mac-only](recovery-transfer.md#verify-before-fetch).
5. Reconnect as `trial_mac` and prove sync. Run
   `vault_members vault_trial retire` with the temporary password.
   It opens a session, removes the admin, confirms absence and checks
   that both password and prior cookie lose identity and database access.
   Run `vault_members vault_trial verify` with the same roster and passwords.
   Require fresh member sync and [pre-phone checks](../tests/devices.md).
   Clear temporary client credentials. Deny phones on failure.

## Phone setup

1. Pause Mac sync. For each phone substitute **only** its member login in
   the verified Mac settings. Check endpoint, database, username,
   encryption and paths. Use the plugin locally to create a fresh encrypted
   setup URI with a unique strong password. Restore Mac login before
   resuming. Never send phones Mac or admin credentials.
2. After retirement, proven denial and approval, follow
   [the sync policy handoff](access.md). Require the full three-device
   access matrix. Deliver each encrypted URI directly to its phone and the
   password via a separate protected channel. Avoid cloud clipboards,
   online QR generators, screenshots and synced messages. Keep links secret
   until credentials rotate. Exposed recovery keys also require a new
   encrypted vault and fresh keys.
3. Install the same plugin version in each phone's new empty local vault.
   Verify the phone login. Match imported paths, encryption settings and
   full chunk downloads to the Mac. **Fetch** from the existing remote. Stop on
   overwrite or rebuild prompts. Discard links and clear clipboards.
   Complete the [device trial](../tests/devices.md).

## Remove or replace one device

Deny the old Tailscale node first. [Revoke before replacement](replace-device.md).
