# Vault access checks

Use fresh TCP connections in both families. Each vault row lists every allowed
port among 22, 443, 5984 and 15984. A dash means none. Policy allows
HTTPS before publication but the application must remain unavailable until
Serve is enabled. No other vault grants are permitted.

| Source → target | Mac-only | Sync |
| --- | --- | --- |
| Mac → vault | 22, 443 | 22, 443 |
| iOS → vault | – | 443 |
| Android → vault | – | 443 |
| unrelated peer → vault | – | – |
| off-tailnet → public IPv4 | – | – |
| AI → vault | – | – |
| vault → AI | – | – |
| peer → existing unrelated service | baseline | baseline |

For the unrelated service record its legitimate access before any change.
Compare both phases to that baseline, including all existing permissions
and denials. The offline fixture uses TCP 443 as one positive control.

## Offline regression

Run the [synthetic policy check](offline/access.md).
Never supply private data. Validate real policies separately.

## Private acceptance gates · pending

1. In Tailscale's [policy validator](https://tailscale.com/docs/reference/syntax/policy-file)
   test the complete merged policy including existing ACLs, grants and
   tests. Use a non-saving validation operation. In each unsaved draft
   temporarily append `{"src":["*"],"dst":["*"],"ip":["*"]}` to grants.
   Require phone SSH denial assertions to fail for both families, plus
   phone HTTPS denials in Mac-only mode. Discard the unsafe drafts. Never
   save this control. Validate both clean drafts without saving. Require
   every assertion including unrelated permissions to pass. Review all
   other ports and protocols separately. Follow the
   [approval sequence](../docs/access.md).
2. In each approved phase confirm `sudo tailscale serve status` on the
   guest lists only tailnet HTTPS on the exact name and the expected
   loopback proxy. From the Mac run `tailscale ping "$sync_fqdn"` and
   confirm a fresh DERP relay. Ping alone cannot verify TCP permissions.
   Match MagicDNS A and AAAA to the guest. From each allowed client
   verify the trusted chain and name and require anonymous HTTP **401**
   for `/_all_dbs` without redirects, stored credentials or TLS overrides.
   On the Mac run both requests.

   ```bash
   curl -q --noproxy '*' -4sS --max-time 10 -o /dev/null -w '%{http_code}\n' "https://$sync_fqdn/_all_dbs"
   curl -q --noproxy '*' -6sS --max-time 10 -o /dev/null -w '%{http_code}\n' "https://$sync_fqdn/_all_dbs"
   ```

3. Close reused sessions. For every matrix row and port use a fresh
   connection to each literal address, such as `nc -vz -w 5 "$address" "$port"`
   or a mobile TCP tester with a five-second timeout. Confirm Mac SSH with
   the pinned key, no multiplexing and sudo. Verify drops for denials,
   including both backend ports even on the Mac. A refused connection,
   bad route, missing listener or TLS error alone cannot prove a filter.
   Confirm source connectivity and correlate with policy, listener and
   firewall evidence. For off-tailnet use an independent public client,
   confirm no public IPv6 and no public DNS route to Serve. For AI use
   an approved isolated stand-in with equivalent policy and both addresses,
   testing each direction with controlled listeners during the trial.
   Check the real identities in policy only. Leave real AI untouched.
4. Repeat after an approved guest reboot in each phase. Recheck guard,
   console root lock, database and bridge isolation, Serve persistence,
   tag, relay, DNS, certificate and every fresh connection. Record time,
   policy revision, source, family, destination, port, observed result and
   evidence privately. Missing or ambiguous results keep the gate open.
