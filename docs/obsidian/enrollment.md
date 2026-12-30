# Enroll one encrypted vault

Start with separate approval and [verified Mac-only access](access.md),
including trusted HTTPS, pinned SSH and both phones denied. Use the exact
verified MagicDNS name `sync_fqdn` in `https://<sync_fqdn>` on the Mac.
Use only synthetic data in `vault_trial` through a successful restore.
For approved migration repeat from Mac-only with a new `vault_main`,
fresh credentials, keys and invitations. Never run a creation wizard
against a populated or restored database.

## Local account commands

In a private interactive SSH terminal on the guest as `vaultops`, define
this function. Disable recording, tracing, clipboard history and input
logging first. Require a healthy isolated CouchDB and no concurrent setup
or restore. Use a real terminal, never a pipeline or command-line secrets.

```bash
vault_members() {
  local pid
  pid=$(systemctl show -p MainPID --value couchdb.service) || return 1
  [[ $pid =~ ^[0-9]+$ && $pid -gt 1 ]] || return 1
  sudo -n nsenter --target "$pid" --net -- /usr/bin/python3 -I /opt/vault/db/members.py "$@"
}
```

The tool checks the loopback namespace before reading the protected
maintenance password. Keep that account local. Generate distinct random
32-character alphanumeric passwords privately and retain them in a secure
password manager for verification and revocation. Enter each only at its
hidden prompt. For `vault_trial` the usernames are `trial_bootstrap`,
`trial_mac`, `trial_ios` and `trial_android`. For `vault_main` use the
`main_` prefix. Each member has no roles. Use separate passwords for
encryption and for each invitation.

Require exit zero and `Membership checks passed.` after each operation.
On failure pause clients, stop Serve and keep phone access closed. Changes
can be partial. Inspect account presence and membership locally without
printing secrets. Run `vault_members vault_trial retire` for any outstanding
trial administrator even if a wizard failure left the database missing.
Use `vault_main` instead for a main administrator. Retirement verifies
the administrator cookie independently and never recreates a database.
Escalate unresolved failures to the owner with the service closed.
Never retry by dropping a database or resetting a client.

## Mac only

1. Confirm an unused database name and the absence of valuable remote
   data. Run `vault_members vault_trial bootstrap`. This is the only action
   that creates a database. It refuses an existing one, closes membership
   to admins, confirms zero documents and provisions a temporary **server
   administrator**. Minimize this window. Keep other clients paused.
2. Use a local Mac vault outside any competing sync folder. Install
   Self-hosted LiveSync 1.0.59. Keep replication paused. Use the
   [setup wizard](https://github.com/vrtmrz/obsidian-livesync/blob/1.0.59/docs/quick_setup.md)
   on this Mac only with the verified HTTPS endpoint, exact database and
   temporary login. Never export administrator settings. Permit recreation
   only of this confirmed new empty remote. Stop if the wizard attempts to
   change server configuration or upload before the following checks.
3. **Before first upload** enable E2EE V2, path and property obfuscation,
   internal property encryption and a random ID key. Disable plaintext
   acceptance, on-demand chunks, hidden files and customization sync. Save
   the distinct vault passphrase and ID recovery code offline and verify
   recovery material privately. Check the settings again before starting
   the initial upload. Wait for convergence, then pause replication.
   Identifiers, sizes, timing and revisions remain visible to the server.
4. Run `vault_members vault_trial apply` and enter `mac ios android` at
   the devices prompt, then each password in that order. This is the
   **complete** intended roster. The tool creates missing device users,
   authenticates existing ones without changing passwords, writes and
   reads back exact `_security`, checks anonymous denial and confirms each
   login. Repeat after any wizard recreation or restore before allowing
   clients back. Never silently omit a user to revoke it.
5. Replace the Mac login with `trial_mac`, reconnect and prove ordinary
   replication. Run `vault_members vault_trial retire` with the original
   temporary password. It opens a session, removes the administrator,
   checks absence and verifies that both password and prior cookie lose
   their session identity and database access.
   Run `vault_members vault_trial verify` with the same roster and member
   passwords. Require fresh member sync and the
   [pre-phone checks](../../tests/obsidian/devices.md). Clear temporary
   credentials from the client. Keep phones denied on any failure.

## Phone setup

1. Pause Mac sync. For each phone separately, use the confirmed member
   configuration on the Mac with **only** that phone's member login
   substituted. Verify endpoint, database, username, encryption settings
   and path identity. Generate a fresh encrypted setup URI locally using
   the plugin, with a unique strong link password. Restore the Mac login
   before resuming. Never send a Mac or admin login to a phone.
2. Follow [the sync policy handoff](access.md) only after retirement,
   denial proof and approval. Require the full three-device access matrix.
   Deliver each encrypted URI directly to its intended device and the
   password via a separate protected channel. Avoid cloud clipboards,
   online QR generators, screenshots and synced messages. Treat copied
   links as secrets until credentials rotate. Exposed recovery keys also
   require a new encrypted vault and fresh keys.
3. On each phone install the same plugin version in a new empty local
   vault. Verify the imported settings against the Mac, including the
   correct individual login, paths, all encryption options and full chunk
   downloads. Choose **Fetch** from the existing remote. Stop on prompts
   to overwrite or rebuild the remote. Discard links and clear clipboards.
   Complete the [device trial](../../tests/obsidian/devices.md).

## Remove or replace one device

Deny the node first in Tailscale, remove both address grants and approval,
terminate existing connections and verify denial. Preserve unsynced edits
if safe. For a lost Mac use trusted console recovery and an independently
approved replacement admin path. Never grant a phone SSH.

Run `vault_members vault_trial revoke`, enter one device such as `ios`
and the stored current password. It establishes a prior session, removes
membership, verifies the new policy, deletes the user and requires denial
of both the password and that cookie. Both must fail authentication or
show only an anonymous identity at `/_session` and lose database access.
With no members the only allowed member role is `_admin`. Verify the
remaining roster with `verify` if nonempty. Keep access closed on failure. If a password is unavailable,
isolate the node and service until the owner can complete local recovery.

Existing copies and keys remain readable. For planned replacement use
`apply` with the full approved roster and a fresh password for the removed
user, then `verify`, a new invitation and Fetch into an empty vault.
Recheck the old login and session after re-enrollment. Rotate exposed keys
by migrating to a newly encrypted remote before sharing further sensitive
data with a replacement device.
