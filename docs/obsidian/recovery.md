# Recover and maintain the vault

**Migration stays blocked until a completed automatic backup passes the
[recovery checks](../../tests/obsidian/recovery.md).** Use synthetic
`vault_trial` only. Obtain separate approval for paid resources,
maintenance, enrollment, access changes, cleanup and eventual migration.
Freeze production Terraform changes during the drill. Keep the original
image ID pinned, protections on and release record intact.

Keep an encrypted private record outside Git and CI. Include approvals,
resource IDs, versions, access results, backup age, recovered revision,
both hash comparisons, rollback outcome, UTC start and finish, downtime,
possible lost edits and cleanup evidence. Keep secrets and cookies out
of arguments, logs and reports.

## Maintenance window

1. Check daily for a completed backup within 24 hours, seven rotating
   daily slots and trusted TLS with at least 30 days remaining per
   [access](access.md). Check disk space and inodes for concurrent shard
   and index compaction copies, write growth and upgrade staging.
   Stop on uncertain headroom. Daily backups may capture inconsistent
   writes and disappear with the server.
2. Save unsynced edits separately, drain queues and pause all clients.
   Stop Serve as in access, then stop `bridge.socket`, `bridge.service`
   and `couchdb.service` in order. Verify no open database files.
   Make independent encrypted copies of the complete data tree below,
   all CouchDB configuration including local overrides and VM arguments,
   protected maintenance files, guard, service units, deployment settings
   and clients. Preserve permissions and test a restore against a file
   manifest. Reserve secret-bearing configuration for same-host rollback.
3. Rehearse the upgrade and rollback on an isolated disposable recovery
   VM first. Stage both old and new Ubuntu packages, kernel, CouchDB,
   Tailscale and client releases offline. Verify repository signatures,
   freshness, hashes and dependencies on a trusted workstation. Require
   signed release evidence or an independently reviewed and signed bundle
   for other artifacts. Recheck signatures and digests on receipt.
   Keep guest repository access closed. Review package hooks and prevent
   service starts during offline installation. Reject missing dependencies
   or unexpected removals. Check guard ordering, isolation drop-ins,
   masks and effective configuration before restarting. Use separate
   synthetic vaults for client tests.
4. On failure keep writes closed. Restore matching previous binaries,
   kernel, configuration and stopped data **together**, including
   matching client versions and copies. Never open upgraded files with
   older binaries. If OS rollback is uncertain recover on a clean matching
   VM. Repeat verification before resuming.
5. With console recovery ready, restore intended startup and authorized
   Serve mapping. Reboot without manual unlock or service starts. Require
   guard, tailscaled, SSH, CouchDB, bridge socket and Serve to return
   automatically, authenticated readiness and correct namespaces after
   activation. Repeat the [access matrix](../../tests/obsidian/access.md)
   for the authorized phase including both address families, TLS, relay
   and denials. Recheck seed, roster, revision and clean Fetch as below
   without changing original accounts. After rehearsal repeat the window
   with fresh copies on the approved original. Resume writers one at a
   time only after all checks pass. Verify the next daily backup.

## Choose the recovery point

After the [device trial](../../tests/obsidian/devices.md), pause writes
at convergence. Record relative paths and SHA-256 for the final note and
attachment from a verified clean client. Check both against the source.
Save the matching remote document ID and winning `_rev`, roster,
database settings and a digest of the canonical JSON of
`/vault_trial/_local/obsidian_livesync_sync_parameters` privately.
Confirm a populated Security Seed. Retain the offline encryption
passphrase, ID recovery code, plugin settings and current member passwords
separately. Never put decryption material on the server.

Wait for a completed daily backup of that server taken after the recorded
revision while writes remain paused. Verify ID, status, time, architecture
and disk size. Preserve the original and clients. Never rebuild in place.

## Allow only a live ISO

1. Rehearse ISO boot and VNC controls on a blank disposable guest. Verify
   trusted live media, boot order, no disk fallback or automatic mounts.
   Private-only guests cannot rely on Cloud Firewall or Rescue. If
   isolation cannot be proved, **STOP**.
2. Use a new empty dedicated private network without routes, gateways,
   forwarding, peers or attached services. Create a separate restore
   from that backup in `hel1`, x86 `cx23`, 2 shared vCPUs, 4 GB RAM,
   40 GB system disk. Require space for all data and staging on each
   guest. Use these creation options.

   `--start-after-create=false --without-ipv4 --without-ipv6 --network <isolated>`

3. Independently read back server ID, **off** state, neither public IP,
   only that network, zero other peers, zero configured routes or gateways
   and verified ISO first. Any mismatch means **STOP before power-on**.
   A copied node with active tailnet access is unsafe. Start only the
   live ISO via VNC with networking disabled. Never boot the installed
   system or join the copied node to the tailnet.
4. Identify the restored root by disk ID, partition, filesystem UUID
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
   and actual source patch level and hashes. At VNC stop the database and
   bridge as above and relock root before logout, even on failure.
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
3. Follow [access commissioning](access.md) with a dedicated recovery
   tag and unique neutral name. Adapt tests, tag ownership, enrollment
   and grants to that tag, check overlaps and preserve production grants.
   Save only the approved Mac-only recovery policy. Verify a fresh node
   ID, console host key, exact DNS name, trusted HTTPS, root relock and
   Mac-only matrix including reboot. Never reuse the production tag.
4. On the Mac use a **new empty** local trial vault with LiveSync 1.0.59,
   verified recovery endpoint, fresh member login and offline kit.
   Restore original encryption and ID settings, require full chunks
   and choose **Fetch** only. Reject rebuild, reset or upload prompts.
   After convergence disconnect, open both files and run
   `shasum -a 256 -- note.md attachment.bin` using the recorded paths.
   Both hashes must match exactly. Never use cached originals as proof.

## Close the drill

On failure stop writes and preserve independent encrypted copies of every
device including unsynced edits. Reconcile versions, attachments and
deletions manually on a trusted device, retaining conflicts separately.
If no verified recovery point works, obtain approval to enroll a new
empty database on a clean service with fresh keys from the reconciled
copy. Record loss of server-only history and any missing changes.
Repeat the automatic backup drill before migration.

On every outcome stop recovery Serve, revoke temporary grants and node
approval, end sessions and confirm denial. Compare current inventory and
policy with the original private record. Remove only approved drill IDs,
including temporary guests, IPs, links, network, firewall, keys and ISO
attachments. Verify absence, charges, unchanged source backups and
protections, original access matrix and a fresh steady deployment check.
Record unresolved resources or failures and keep migration blocked.
