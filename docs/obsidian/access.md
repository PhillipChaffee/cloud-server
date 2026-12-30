# Commission private access

Use this after the [deployment gates](deploy.md), including a steady plan,
successful clone isolation tests, and separate owner approval for account
changes and enrollment. Use synthetic data through restore. Keep identities,
policy versions, addresses, fingerprints, login URLs and test evidence private
on encrypted storage outside Git and CI. Stop on missing evidence or drift.

## Prepare both policy drafts

1. Save the current complete policy and inventory privately. Verify device
   approval is enabled. Match device IDs and both Tailscale addresses to
   owner-approved devices independently. Review existing approvals, tag
   assignments and preauthorized keys. Reserve `tag:vault` for this one guest
   with only the owner as explicit tag owner. Check privileged admins too.
2. Merge the [synthetic Mac-only example](../../ops/obsidian/policy.example.hujson)
   into a **private copy** using the real owner and individual IPv4 and
   IPv6 host aliases (suffix `6`). Substitute a known existing unrelated
   permission and its tests for peer → service. Never grant a new permission
   for that control. Preserve unrelated access and tests. Never install the
   example wholesale. Revoke stale addresses before device removal or reuse.
3. Review every ACL and grant in both directions, including default allow,
   wildcards, groups, user identities, address ranges, IP sets, tags and
   shared access. Remove overlaps because permissions add together.
   Permit only the listed inbound TCP flows and no vault-initiated access.
   Exclude Funnel capabilities, Tailscale SSH, extra tags, route approvals,
   subnet routing and exit nodes for this guest. Check for indirect paths to
   the AI host. Device access covers every app on the device.
4. For the second draft only, append this one grant to `grants`. In each
   of the four phone tests move `tag:vault:443` from `deny` to `accept`.
   Keep SSH and both backend ports denied.

```json
{"src":["ios","ios6","android","android6"],"dst":["tag:vault"],"ip":["tcp:443"]}
```

Run the [merged policy checks](../../tests/obsidian/access.md) without
saving either draft. After all pass and owner review, save **only Mac-only**
and read back the effective policy. Enable MagicDNS and HTTPS after the
owner accepts that the full neutral machine and tailnet DNS name will appear
in public [certificate transparency logs](https://tailscale.com/kb/1153/enabling-https).
Check for name collisions before requesting a certificate.

## Enroll at the console

Use the owner's protected Hetzner Console password reset and VNC session
for the verified server ID. Never record a password or login URL.
Check `/etc/vault/ready`, `guard.service`, `nft list table inet vault`,
closed metadata, matching destination sets and masked SSH service and socket.
Confirm Linux Tailscale 1.106.6, fresh unenrolled state, no existing Serve
or Funnel configuration, forwarding off and no public ingress. Run as root.

```bash
tailscale up --advertise-tags=tag:vault --ssh=false --accept-routes=false --netfilter-mode=off
```

Complete the interactive login privately on the Mac. Verify the pending
node against the console and approve only that device. Check Running,
both IPs, sole tag, no advertised routes or exit node, and actual neutral
DNS name. Recheck the policy against the assigned addresses, including
rules that could bypass tag tests. Device approval controls enrollment.
Tailscale policy selects peers. The guest guard accepts tailnet TCP 22
and 443 by interface and address range and cannot identify the Mac.

```bash
/opt/vault/host/transport enable-ssh
ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub
```

Pin the Ed25519 fingerprint from VNC. From the approved Mac use
`ssh -o HostKeyAlgorithms=ssh-ed25519 vaultops@"$sync_fqdn"` with the
actual MagicDNS name as a candidate. Accept only the exact console
fingerprint. Reject changed pins. Require `sudo -n id -u` to return 0,
no forwarding and a second independent login. At VNC run `passwd -l root`
and verify locked status with `passwd -S root` before logging out. On
failure relock root before leaving the console and halt commissioning.
Retain owner reset access for recovery. Never open public SSH.

## Publish and hand off

Require successful authenticated database readiness, the database confined
to its own loopback on 5984 and only the socket on host 127.0.0.1:15984.
Compare actual namespaces, interfaces, routes and listeners using
`lsns -t net`, `ss -lntp` and `nsenter -t PID -n` with the CouchDB main
PID. Verify an ordinary host process cannot reach either port. Require the
[database lab](../../tests/obsidian/database) isolation and restart tests
on a matching disposable clone. Never run its fault injections here.
After isolation and Mac SSH checks pass, run on the guest.

```bash
sudo tailscale serve --bg --https=443 http://127.0.0.1:15984
sudo tailscale serve status
```

Verify the activated bridge shares CouchDB's network namespace and differs
from the host after the first request. Complete the Mac-only live matrix
and reboot checks. Stop Serve with `sudo tailscale serve --https=443 off`
if publication is unsafe. After Mac-only acceptance, hand the verified
`sync_fqdn` privately to the Mac for [initial enrollment](enrollment.md).
Keep both phones denied until the Mac syncs as a member and the temporary
administrator is removed and proved denied, including its prior session.

Only then obtain separate approval for phone sync, rebase the
second draft on current policy, rerun both unsaved validations, then save
and verify the sync policy and repeat all checks. On failure remove the
phone grant, restore Mac-only tests, terminate existing connections and
verify again. Release `sync_fqdn` privately to phones only after sync
acceptance. Use the exact verified DNS name without trailing dot, scheme,
path or port.

## Maintain relay and certificate access

Daily on the Mac repeat the trusted HTTPS test and inspect the served
leaf. Alert on failed checks or less than 30 days remaining.

```bash
openssl s_client -connect "$sync_fqdn:443" -servername "$sync_fqdn" </dev/null 2>/dev/null |
  openssl x509 -noout -serial -enddate -checkend 2592000
```

Review current [Tailscale destinations](https://tailscale.com/docs/reference/faq/firewall-ports),
the full applicable DERP map and [ACME endpoints](https://letsencrypt.org/docs/integration-guide/#firewall-configuration).
Include controlplane.tailscale.com, login.tailscale.com, every applicable
relay including fallback regions, acme-v02.api.letsencrypt.org and any
additional required names. For each, check `dig +short A "$name"` and
`curl --noproxy '*' -4IsS --max-time 10 "https://$name/"` from the Mac.
Require trusted TLS, investigate changed or missing answers and compare
all A records, CNAME targets and map IPs against guest resolver results,
both filters and previous evidence. Mac DNS alone may miss regional
answers. Keep HTTPS restricted to reviewed IPv4 /32s. Never enable broad
egress for rotation. Check DNS and NTP health and approved destinations too.

1. Coordinate **both** filters before editing either. Save previous sets,
   prepare the union and final sets, check capacity and keep console recovery
   ready. Use the [release procedure](deploy.md) for each cloud change,
   changing only `egress`. Run `python3 tools/obsidian/release.py check "$RUN" refresh`
   and require only the existing firewall to update in place. Keep original
   `initial_endpoints` and release evidence. Review, apply the saved plan,
   back up state and verify steady and actual rules each time.
2. Widen **cloud first**, then run `sudo /opt/vault/host/transport refresh FILE`
   on the guest with a private root-owned JSON file containing the entire
   union of `https`, `dns`, `ntp` arrays. Compare nft sets and persisted
   `/etc/vault/transport/active.json` with the intended values.
3. Before pruning, use a console-backed approved restart of tailscaled to
   verify fresh control and relay connections. Require trusted HTTPS,
   actual renewal (new serial and later expiry) and a second independent
   pinned SSH session. Confirm new destinations in use. Keep overlap while
   renewal is pending. A cached certificate alone proves nothing about ACME.
4. Prune **guest first** with the final file, retest, then prune cloud
   with a second reviewed refresh. Repeat fresh connection and reboot
   checks. On failure stop, compare live and saved state from the console,
   restore the reviewed overlap cloud first then guest and retest. Relock
   root after any reset. Preserve both filters throughout recovery.
