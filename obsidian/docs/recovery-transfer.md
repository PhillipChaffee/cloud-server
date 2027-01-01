# Transfer and verify the recovered database

Start with the [backup drill](recovery.md). Continue only in the isolated
live ISO. Never boot the copied system. On failure,
[close the drill](recovery.md#close-the-drill).

## Mask the restored system offline

Identify the restored root by disk ID, partition, filesystem UUID
and layout. Mount it under a distinct `source_root` with execution,
devices and setuid disabled. On this disposable copy only, disable
cloud-init with `etc/cloud/cloud-init.disabled`. Mask enrollment hooks,
`vault-bootstrap.service`, `tailscaled.service`, SSH service and socket,
CouchDB and both bridge units in the **mounted** system. Move any
local unit file such as `etc/systemd/system/vault-bootstrap.service`
aside on the copy before placing its same-name link to `/dev/null`.
Check masks offline and remount read-only. Never chroot or run its
binaries. Keep the ISO free of enrollment and forwarding.

## Transfer only the database

1. Prepare a separate clean recovery VM from the verified unenrolled
   image with the same size and location, reviewed first-boot inputs,
   approved Mac key and both [deployment filters](deploy.md). Use
   separately approved temporary resources outside production state.
   Use the [temporary root console procedure](deploy.md) for bootstrap
   and fresh identity checks before enrollment. Match
   Ubuntu 24.04 amd64, Linux Tailscale 1.106.6, CouchDB `3.5.4.2~noble`
   and actual source patch level and hashes. At VNC stop `bridge.socket`,
   `bridge.service` and `couchdb.service` in order. Verify no open
   database files. Relock root before logout, even on failure.
   Power off both guests, attach the isolated link and
   remove receiver public connectivity before either ISO starts again.
   Recheck both verified ISO boot targets, start with interfaces down
   and remount the identified source read-only. Recheck offline masks.
   Mount the identified clean root separately with services offline.
2. Compare effective source settings with the clean guest, including
   `couchdb@127.0.0.1`, single-node layout, shard and index directories,
   engine, limits, authentication and CORS. Reproduce only reviewed
   necessary nonsecret differences. Require the pinned layout. Keep
   the fresh machine ID, SSH keys, unenrolled Tailscale state, Erlang
   cookie, maintenance password, admin file and fresh session signing
   secret. Never import host state, bootstrap markers or entire configs.
3. Check the network again. Allow exactly the two ISO guests with only
   their directly connected private subnet, no gateway, default or custom
   routes, public connectivity or forwarding. Use static private addresses
   and default-deny ISO filters allowing only receiver-initiated SSH to
   the source and established replies. Generate ephemeral Ed25519 host
   and client keys in RAM. Compare both SHA-256 fingerprints via the
   independent VNC consoles. Pin the exact host key in a dedicated file,
   require strict host checking and restrict the sole authorized client
   key to the receiver address and a forced read-only archive command.
   Disable passwords, interactive shells, PTY, agents and forwarding.
   Bind the temporary daemon only to the source private IP.
4. Verify all mounted path components are local and real. The package
   link `/opt/couchdb/data` points to **absolute** `/var/lib/couchdb`.
   Following it can select the ISO's own directory. Set `source_root`
   to the verified absolute mount point inside the forced command.
   Fail on unset, empty or root values. Never accept client input.
   Use Bash in the trusted ISO and compare the canonical mount path
   against the verified disk identity before streaming.

   ```bash
   [[ ${source_root:-} == /* && $source_root != / ]] || exit 1
   [[ $(realpath -e -- "$source_root/var/lib/couchdb") == "$source_root/var/lib/couchdb" ]] || exit 1
   mountpoint -q -- "$source_root" || exit 1
   tar -C "$source_root/var/lib/couchdb" -cf - .
   ```

5. Stream over pinned SSH to private staging on the receiver. Check
   both exit statuses. Reject unsafe paths, links, devices and unexpected
   mounts before extraction into an empty directory. Compare the complete
   relative file list, sizes and SHA-256 manifest with the stopped source
   via authenticated evidence. Include hidden files, indexes, shards,
   `_nodes`, `_dbs`, `_users`, every other system database and local
   records. Replication alone skips local documents. Replace the entire
   stopped clean data directory with the verified tree, never merge.
   Preserve modes and set ownership to the destination CouchDB UID and GID.
6. Stop temporary SSH, discard temporary keys and access, unmount and
   power off both guests. Disconnect both ends and verify detachment
   before restoring filtered IPv4 egress on the **clean receiver only**.
   Confirm no private link, public ingress or public IPv6. Eject only
   the receiver ISO. Leave the copied node off.

## Verify before Fetch

1. Boot the clean guest without enrolling. Keep SSH and Serve off. Verify
   the receiver ID and use the owner's protected Hetzner Console password
   reset for temporary root access over VNC. Keep passwords private.
   Disable recording, tracing, clipboard history and input logging.
   In this interactive root Bash session verify guard, database isolation
   and readiness. Define [`vault_members`](enrollment.md#local-account-commands)
   here, omitting `sudo -n` as root. Use hidden prompts and authenticated
   in-memory checks inside the database namespace. Require
   only the fresh maintenance administrator, no bootstrap account, no
   unexpected users, databases or replication jobs and fresh cookie
   signing material. Verify exact trial roster and `_security` with
   `vault_members vault_trial verify` using original passwords.
   Check the populated Security Seed document against its saved digest
   and winning document revision against the recorded value. Stop on
   missing, stale, conflicting or unreadable data. Never regenerate the
   seed or run the creation wizard.
2. Capture one valid session per member in memory for subsequent checks.
   On this receiver only run `vault_members vault_trial revoke` once per
   restored device with its original password. Require prior session and
   password denial for each and admin-only membership after the last.
   **Apply alone leaves existing passwords unchanged.** Run
   `vault_members vault_trial apply` then `vault_members vault_trial verify`
   with only `mac` and a fresh unique password. Recheck old password and
   cookie denial after name reuse and restart, including any retained
   source sessions. Keep phones denied. If credentials or evidence are
   missing, stop with access closed. Before leaving VNC, even on failure,
   run `passwd -l root` and verify locked status with `passwd -S root`.
   Log out before starting separate access commissioning.
3. Follow [access commissioning](access.md) through Mac-only checks.
   Skip initial vault enrollment and phone grants. Use a dedicated
   recovery tag and unique neutral name. Adapt tests, tag ownership,
   enrollment and grants. Check overlaps. Preserve production grants
   and never reuse the production tag. Save only approved Mac-only
   recovery policy. Verify fresh node ID, console host key, exact DNS
   name, trusted HTTPS, root relock and Mac-only matrix including reboot.
4. On the Mac use a **new empty** local trial vault with LiveSync 1.0.59,
   verified recovery endpoint, fresh member login and offline kit.
   Restore original encryption and ID settings, require full chunks
   and choose **Fetch** only. Reject rebuild, reset or upload prompts.
   After convergence disconnect, open both files and run
   `shasum -a 256 -- note.md attachment.bin` using the recorded paths.
   Both hashes must match exactly. Never use cached originals as proof.

[Close the drill](recovery.md#close-the-drill) on every outcome.
