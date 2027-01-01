# Maintain relay and certificate access

Daily on the Mac, repeat the [trusted HTTPS test](../tests/access.md) and
inspect the served leaf certificate. Alert on failure or under 30 days
remaining.

```bash
openssl s_client -connect "$sync_fqdn:443" -servername "$sync_fqdn" </dev/null 2>/dev/null |
  openssl x509 -noout -serial -enddate -checkend 2592000
```

Review current
[Tailscale destinations](https://tailscale.com/docs/reference/faq/firewall-ports),
the full applicable DERP map and
[ACME endpoints](https://letsencrypt.org/docs/integration-guide/#firewall-configuration).
Include controlplane.tailscale.com, login.tailscale.com, all applicable relays
including fallback regions, acme-v02.api.letsencrypt.org and other required
names.

On the Mac, run `dig +short A "$name"` and
`curl --noproxy '*' -4IsS --max-time 10 "https://$name/"` per name. Require
trusted TLS. Mac DNS can miss regional answers. Compare all A records, CNAME
targets and map IPs with guest resolution, both filters and prior evidence.
Investigate changes or missing answers. Verify DNS and NTP health and approved
destinations.

## Rotate destinations

Restrict HTTPS to reviewed IPv4 /32s throughout. Never open broad egress.

1. Coordinate both filters before edits. Save previous sets, prepare union and
   final sets, check capacity and keep console recovery ready. For each cloud
   change, follow the [release procedure](deploy.md). Change only `egress`.
   Preserve original `initial_endpoints` and release evidence. Run
   `./server plan obsidian --mode refresh`. Require only an in-place update to
   the existing firewall. Review and apply the saved plan. Verify Proton Drive
   sync, steady plan and live rules each time.
2. Widen **cloud first**, then run
   `sudo /opt/vault/host/transport refresh FILE` on the guest. Use a private
   root-owned JSON file with the full union of `https`, `dns` and `ntp` arrays.
   Check nft sets and persisted `/etc/vault/transport/active.json` against the
   union.
3. With approval and console access, restart tailscaled. Verify fresh control
   and relay connections, new destinations in use, trusted HTTPS and a second
   independent pinned SSH session. Keep overlap until actual ACME renewal
   yields a new serial and later expiry. A cached certificate cannot prove ACME
   access.
4. Prune **guest first** with the final file. Retest, then prune cloud with a
   second reviewed refresh. Repeat fresh connection and reboot checks.

On failure, stop. Compare live and saved state at the console. Preserve both
filters. Restore reviewed overlap, cloud first then guest. Retest. Relock root
after any reset.
