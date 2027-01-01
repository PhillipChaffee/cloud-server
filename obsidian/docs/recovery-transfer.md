# Transfer and verify the recovered database

[Isolated live ISO only](recovery.md). **Never boot, chroot into or run
binaries from restored OS.** Always [close drill](recovery.md#close-the-drill).

## Mask the restored system offline

1. Match disk ID, partition, filesystem UUID and layout. Mount copy
   at distinct `source_root` with `noexec,nodev,nosuid`. Keep ISO
   unenrolled without forwarding.
2. On copy only create `etc/cloud/cloud-init.disabled`. Mask enrollment hooks,
   `vault-bootstrap.service`, `tailscaled.service`, SSH service/socket,
   CouchDB and both bridge units. Move local units aside before linking
   their names to `/dev/null`. Verify masks offline. Remount read-only.

## Transfer only the database

1. Separately approve [receiver deployment](deploy.md) outside production
   state. Match size/location. Use verified unenrolled image, reviewed inputs,
   approved Mac key, both filters and VNC. Verify bootstrap, fresh identity, Ubuntu
   24.04 amd64, Tailscale 1.106.6, CouchDB `3.5.4.2~noble`, source patches
   and hashes. [Stop receiver services](maintenance.md) and verify files
   closed. Always verify root relocked before logout.
2. Power off both. Attach isolated link. Remove receiver public access.
   Verify both ISOs and boot targets. Boot with interfaces down. Remount
   verified source read-only, check masks and mount verified receiver
   root separately with services off.
3. Match single-node `couchdb@127.0.0.1`, pinned layout, shard/index paths,
   engine, limits, authentication and CORS. Apply only reviewed, necessary
   nonsecret changes. Keep fresh machine ID, SSH keys, unenrolled Tailscale,
   Erlang cookie, maintenance password, admin file and signing secret.
   Exclude host state, bootstrap markers and whole configs.
4. Only two ISOs on static private subnet without gateway, other
   routes, public access or forwarding. Both filters allow only receiver
   SSH to source and established replies. Bind only to source private IP.
   Generate temporary Ed25519 keys in RAM. Compare both SHA-256 fingerprints
   via separate VNC consoles. Enforce strict host pin in dedicated file.
   Limit sole key to receiver IP and forced read-only archive. Disable
   passwords, interactive shells, PTY, agents and forwarding.
5. Avoid `/opt/couchdb/data` which can resolve to ISO storage.
   In forced ISO Bash reject client input. Set `source_root` to verified
   canonical mount. Check disk ID and real local path components.

   ```bash
   [[ ${source_root:-} == /* && $source_root != / ]] || exit 1
   [[ $(realpath -e -- "$source_root/var/lib/couchdb") == "$source_root/var/lib/couchdb" ]] || exit 1
   mountpoint -q -- "$source_root" || exit 1
   tar -C "$source_root/var/lib/couchdb" -cf - .
   ```

6. Stream over pinned SSH to private receiver staging. Require both exits
   zero. Reject unsafe paths, links, devices and unexpected mounts before
   extracting into empty directory. Match relative paths, sizes and SHA-256
   to authenticated stopped source manifest including hidden files, shards,
   indexes, all system databases (`_nodes`, `_dbs`, `_users`) and local
   records. Replace stopped receiver data without merging. Preserve modes
   and assign receiver CouchDB UID/GID.
7. Stop SSH. Remove temporary keys and access. Unmount, power off and verify
   both ends detached. Leave copy off. Restore filtered receiver IPv4 egress
   without private link, public ingress or IPv6. Verify and eject receiver ISO.

## Verify before Fetch

1. Boot unenrolled receiver with SSH and Serve off. Verify ID before private
   owner Console reset. In interactive VNC root Bash check guard, database
   isolation and readiness. Use [private prompts and vault_members](enrollment.md#local-account-commands)
   without `sudo -n`. Authenticate in memory inside database namespace.
   Require fresh signing secret and sole fresh maintenance admin.
   Reject bootstrap, unexpected users, databases or replication jobs.
2. Run `vault_members vault_trial verify` with original passwords.
   Match roster, `_security`, populated Security Seed digest and winning
   revision. No wizard or seed recreation. Deny access on gaps in credentials,
   evidence or data, conflicts, stale or unreadable records.
3. Cache one live session per member in memory. **Never revoke on original.**
   Run `vault_members vault_trial revoke` once per restored device with
   original password. Verify each password and session denied, then
   admin-only membership. Apply preserves passwords.
   Run `vault_members vault_trial apply` then `vault_members vault_trial verify`
   for `mac` alone with fresh unique password. After name reuse and restart
   recheck denial of old passwords, cookies and retained source sessions.
   Keep phones denied.
4. Even on failure run `passwd -l root` and verify with `passwd -S root`
   before VNC logout. [Commission Mac-only access](access.md)
   through reboot. Use dedicated recovery tag and unique neutral name.
   Exclude phone grants and vault enrollment. Preserve production grants. Check
   overlaps before saving approved policy. Verify fresh node ID, console
   key, exact DNS, trusted HTTPS, lock and access matrix.
5. In empty new local Mac trial vault use LiveSync 1.0.59, verified endpoint,
   fresh member login, offline kit and original encryption/ID settings.
   **Fetch** all chunks. Reject rebuild, reset or upload. At convergence
   disconnect, open both files and run `shasum -a 256 -- note.md attachment.bin`
   on recorded paths. Match hashes exactly without cached originals.
