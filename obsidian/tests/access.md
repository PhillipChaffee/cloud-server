# Vault access checks

Each phase probe TCP 22/443/5984/15984 over IPv4 and IPv6.
Allow Mac 22/443 both phases. Add iOS/Android 443 only for sync.
HTTPS requires Serve.
Require drops elsewhere including Mac backends, unrelated peer, public
IPv4 and AI both ways. Compare unrelated peer-service allows and denials
before and after (offline TCP 443). Require no change.

## Offline regression

[Run synthetic checks](offline/access.md) without private data.

## Private acceptance gates · pending

1. [Validate](https://tailscale.com/docs/reference/syntax/policy-file)
   both merged drafts without saving. Append
   `{"src":["*"],"dst":["*"],"ip":["*"]}` to each draft's grants.
   Require failed phone SSH denials and Mac-only phone HTTPS denials in
   both families. Discard controls. Require both clean drafts to pass
   including unrelated tests. Review other ports and protocols.
   Follow [approvals](../docs/access.md).
2. Check guest `sudo tailscale serve status` for exact tailnet
   HTTPS and loopback proxy only. Verify fresh Mac DERP with
   `tailscale ping "$sync_fqdn"` and match MagicDNS A/AAAA to guest.
   Require trusted name, chain and anonymous `/_all_dbs` 401 on allowed
   clients. Exclude redirects, credentials and TLS overrides. On Mac run both.

   ```bash
   curl -q --noproxy '*' -4sS --max-time 10 -o /dev/null -w '%{http_code}\n' "https://$sync_fqdn/_all_dbs"
   curl -q --noproxy '*' -6sS --max-time 10 -o /dev/null -w '%{http_code}\n' "https://$sync_fqdn/_all_dbs"
   ```

3. Close sessions. Probe literal IPs with
   `nc -vz -w 5 "$address" "$port"` or mobile equivalent.
   Verify sudo and fresh pinned Mac SSH without multiplexing. Prove
   drops with source connectivity, policy, listener and firewall evidence.
   Reject ping, refusal, missing listeners and routing or TLS errors as proof.
   Test independently off-tailnet. Exclude public IPv6 and public DNS routes
   to Serve. Check real AI only in policy. Probe both ways with approved
   isolated dual-stack equivalent and controlled trial listeners.
4. Repeat after approved guest reboot. Recheck guard, console
   root lock, database and bridge isolation, Serve persistence and tag.
   Privately log time, policy revision, source, family, destination, port,
   result and evidence. Stop on gaps or ambiguity.
