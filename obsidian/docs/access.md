# Commission private access

Pass the [deployment gates](deploy.md) including a steady plan and clone
isolation tests. Require separate owner approval for account changes and
enrollment. Use synthetic data through restore. Keep identities, policy
versions, addresses, fingerprints, login URLs and evidence private on encrypted
storage outside Git and CI. Stop on drift or missing evidence.

## Prepare both policy drafts

1. Privately save the full current policy and inventory. Verify device approval
   is on. Independently match device IDs and both Tailscale addresses to
   owner-approved devices. Review approvals, tag assignments, privileged admins
   and preauthorized keys. Reserve `tag:vault` for this guest alone with the
   owner as sole explicit tag owner.
2. Merge the [synthetic Mac-only example](../ops/policy.example.hujson) into a
   private copy. Use the real owner and individual IPv4 and IPv6 aliases
   (suffix `6`). Preserve unrelated access and tests. Replace peer → service
   with an existing unrelated permission and its tests. Never add access for
   this control or install the example wholesale. Revoke stale addresses before
   device removal or reuse.
3. Permissions add up. Remove overlaps across all ACLs and grants both ways.
   Check default allow, wildcards, groups, user identities, address ranges, IP
   sets, tags, shared access and indirect paths to the AI host. Permit only
   listed inbound TCP. Exclude guest-initiated access, Funnel capabilities,
   Tailscale SSH, extra tags, route approvals, subnet routing and exit nodes.
   Device access covers all apps.
4. In the sync draft only, append this grant to `grants`. Move `tag:vault:443`
   from `deny` to `accept` in all four phone tests. Keep SSH and both backend
   ports denied.

```json
{"src":["ios","ios6","android","android6"],"dst":["tag:vault"],"ip":["tcp:443"]}
```

Run [merged policy checks](../tests/access.md) on both unsaved drafts. After
all pass and the owner reviews both, save **only the Mac-only draft**. Read
back the effective policy.

Enable MagicDNS and HTTPS once the owner accepts public disclosure of the full
neutral machine and tailnet DNS name in
[certificate transparency logs](https://tailscale.com/kb/1153/enabling-https).
Check for name collisions before requesting a certificate.

## Enroll at the console

Verify the server ID. Use the owner's protected Hetzner Console password reset
and VNC. Never record passwords or login URLs.

Check `/etc/vault/ready`, `guard.service`, `nft list table inet vault`, closed
metadata, matching destination sets and masked SSH service and socket. Require
fresh unenrolled Linux Tailscale 1.106.6, no Serve or Funnel configuration,
forwarding off and no public ingress. Run as root.

```bash
tailscale up --advertise-tags=tag:vault --ssh=false --accept-routes=false --netfilter-mode=off
```

Complete interactive login privately on the Mac. Approve only the pending
device verified against VNC. Check Running, both IPs, sole tag, actual neutral
DNS name and no advertised routes or exit node. Recheck assigned addresses
against policy, including rules bypassing tag tests.

Device approval controls enrollment. Tailscale policy selects peers. The guest
guard allows tailnet TCP 22 and 443 by interface and address range. It cannot
identify the Mac.

```bash
/opt/vault/host/transport enable-ssh
ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub
```

Pin the Ed25519 fingerprint from VNC. From the approved Mac, try
`ssh -o HostKeyAlgorithms=ssh-ed25519 vaultops@"$sync_fqdn"` with the actual
MagicDNS name. Reject mismatches and changed pins. Require `sudo -n id -u` to
return 0, no forwarding and a second independent login.

Even on failure, run `passwd -l root` and verify the lock with `passwd -S root`
before VNC logout. Halt on failure. Retain owner reset access. Never open
public SSH.

## Publish and hand off

Require authenticated database readiness, CouchDB confined to its own loopback
(5984) and only the socket on host 127.0.0.1:15984. Compare namespaces,
interfaces, routes and listeners using `lsns -t net`, `ss -lntp` and
`nsenter -t PID -n` with CouchDB's main PID. Verify ordinary host processes
cannot reach either port. Pass [database lab](../tests/database) isolation and
restart tests on a matching disposable clone. Never inject faults here.

After isolation and Mac SSH pass, run on the guest.

```bash
sudo tailscale serve --bg --https=443 http://127.0.0.1:15984
sudo tailscale serve status
```

After the first request, verify the bridge shares CouchDB's network namespace,
separate from the host. Run the Mac-only live matrix and reboot checks. If
unsafe, stop Serve with `sudo tailscale serve --https=443 off`.

After Mac-only acceptance, share the verified `sync_fqdn` privately with the
Mac for [initial enrollment](enrollment.md). Use the exact DNS name without
trailing dot, scheme, path or port. Keep both phones denied until the Mac syncs
as a member and the temporary administrator is removed and proved denied,
including its prior session.

Only then get separate approval for phone sync. Rebase the sync draft on
current policy. Rerun both unsaved validations, save and verify the sync
policy, then repeat all checks. On failure, remove the phone grant, restore
Mac-only tests, terminate existing connections and recheck. Share `sync_fqdn`
privately with phones only after sync acceptance.

## Maintain relay and certificate access

See [daily checks and firewall updates](relay-and-certificate.md).
