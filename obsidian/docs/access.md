# Commission private access

Pass [deployment](deploy.md), steady plan and clone isolation.
Get separate owner approvals for account changes and enrollment.
Encrypt records outside Git and CI. Stop on drift or gaps.

## Prepare both policy drafts

1. Save policy and inventory privately. Require device approval. Audit
   approvals, admins, tags and preauthorized keys. Independently verify
   approved IDs and both IPs. Reserve `tag:vault` for guest.
2. Merge [Mac-only rules](../ops/policy.example.hujson) privately. Name
   owner alone as tag owner. Use individual IP aliases (IPv6 suffix `6`).
   Preserve unrelated rules and tests. Use an existing peer-service grant
   as control. Never add one or install wholesale. Revoke stale IPs before
   removal or reuse.
3. Remove overlapping ACLs and grants both ways including default allow,
   wildcards, users, groups, ranges, IP sets, tags, shares and indirect AI
   paths. Allow only listed inbound TCP across apps. Exclude guest initiation,
   Funnel, Tailscale SSH, extra tags, route approvals, subnets and exit nodes.
4. For sync move only `tag:vault:443` from `deny` to `accept` in all
   four phone tests. Keep SSH and backends denied. Append to `grants`.

```json
{"src":["ios","ios6","android","android6"],"dst":["tag:vault"],"ip":["tcp:443"]}
```

[Validate](../tests/access.md) both unsaved drafts with owner review.
Save and verify **Mac-only**. Enable MagicDNS and HTTPS after owner accepts
[public logging](https://tailscale.com/kb/1153/enabling-https) of full neutral
machine and tailnet DNS name. Check collisions before issue.

## Enroll at the console

Repeat deployment's server ID and owner VNC reset checks.
Never record passwords or login URLs. Require `/etc/vault/ready`,
`guard.service`, matching `nft list table inet vault` sets, blocked metadata,
masked SSH service and socket, fresh unenrolled Linux Tailscale 1.106.6
and no Serve, Funnel, forwarding or public ingress.

```bash
tailscale up --advertise-tags=tag:vault --ssh=false --accept-routes=false --netfilter-mode=off
```

Log in privately on Mac. Approve only VNC-matched pending node.
Verify Running, both IPs against policy including tag bypasses, sole tag,
neutral MagicDNS `sync_fqdn`, no advertised routes or exit node. Guard checks
interface and range. Policy selects peers.

```bash
/opt/vault/host/transport enable-ssh
ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub
```

Pin VNC Ed25519 on approved Mac. Omit final DNS dot.
Run `ssh -o HostKeyAlgorithms=ssh-ed25519 vaultops@"$sync_fqdn"`.
Reject changed or mismatched pins. Require `sudo -n id -u` returning 0,
no forwarding and independent second login.

Even on failure run `passwd -l root` and verify with `passwd -S root`
before VNC logout.
Keep reset access. Never open public SSH.

## Publish and hand off

Require Mac SSH and authenticated readiness. Run [restart and isolation tests](../tests/database)
only on matching disposable clone. Compare guest namespaces, interfaces,
routes and listeners with `lsns -t net`, `ss -lntp` and `nsenter -t PID -n`
using CouchDB's main PID. Require only isolated loopback CouchDB 5984 and
host socket 127.0.0.1:15984, both inaccessible to ordinary host processes.

```bash
sudo tailscale serve --bg --https=443 http://127.0.0.1:15984
sudo tailscale serve status
```

1. After first request verify shared isolated bridge/CouchDB namespace.
   Pass Mac-only checks through reboot.
   If unsafe run `sudo tailscale serve --https=443 off`.
2. Give Mac `sync_fqdn` privately. Complete [enrollment](enrollment.md)
   through member sync, admin removal and password/cookie denial.
   Keep phones denied.
3. Get separate phone approval. Refresh sync draft. Revalidate both unsaved.
   Save sync, verify and retest before sharing `sync_fqdn` privately.
   On failure restore Mac-only grants and tests, end sessions and retest.

## Maintain relay and certificate access

[Daily checks](relay-and-certificate.md)
