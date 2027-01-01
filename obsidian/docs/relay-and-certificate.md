# Maintain relay and certificate access

Daily on Mac check [trusted HTTPS](../tests/access.md) and certificate.
Alert on failure or under 30 days left.

```bash
openssl s_client -connect "$sync_fqdn:443" -servername "$sync_fqdn" </dev/null 2>/dev/null |
  openssl x509 -noout -serial -enddate -checkend 2592000
```

Check [Tailscale](https://tailscale.com/docs/reference/faq/firewall-ports)
(controlplane.tailscale.com, login.tailscale.com, full applicable DERP map
and fallbacks) and [ACME](https://letsencrypt.org/docs/integration-guide/#firewall-configuration)
(acme-v02.api.letsencrypt.org).

Check each name on Mac with `dig +short A "$name"` and
`curl --noproxy '*' -4IsS --max-time 10 "https://$name/"`.
Compare all regional A records, CNAME targets and map IPs with guest DNS,
both filters and prior evidence. Investigate changes or gaps.
Verify DNS/NTP health and approved destinations.

## Rotate destinations

Use approved HTTPS IPv4 /32s. Prepare console recovery. Save both sets.
Check combined and final capacity.

- For cloud [release checks](deploy.md) preserve evidence and
  `initial_endpoints`. Change only `egress`. Run
  `./server plan obsidian --mode refresh`, review and apply saved in-place
  firewall update only. Verify Drive sync, steady plan and live rules.
- On guest run `sudo /opt/vault/host/transport refresh FILE`.
  Match nft sets and `/etc/vault/transport/active.json` to private root-owned
  JSON with complete `https`, `dns` and `ntp` arrays.

1. Apply union cloud first, then guest. With approval restart tailscaled
   at console. Verify fresh control and relay connections to new IPs,
   trusted HTTPS and second independent pinned SSH.
2. Await ACME renewal with new serial and later expiry.
   Prune guest first. Retest before final cloud refresh. Repeat
   fresh connections and reboot checks.

On failure stop. Keep filters. Compare live and saved rules at console.
Restore reviewed overlap cloud first, then guest. Retest. Relock root after resets.
