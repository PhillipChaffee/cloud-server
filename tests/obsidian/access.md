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

Run from the repository root. This checks the complete synthetic fixture,
including its assertions, using only literal alias and tag matches and the
wildcard control. It cannot evaluate a real policy or prove identity binding.
Never feed it private data. Use Python without optimization.

```bash
python3 - <<'PY'
from ipaddress import ip_address
from pathlib import Path
import json

vault = "tag:vault"
phones = ["ios", "ios6", "android", "android6"]
wildcard = {"src": ["*"], "dst": ["*"], "ip": ["*"]}
guide = Path("docs/obsidian/access.md").read_text()
mobile = json.loads(guide.split("```json\n")[1].split("\n```")[0])


def allows(grants, src, dst, port):
    return any(all(value in grant[key] or "*" in grant[key]
                   for key, value in (("src", src), ("dst", dst), ("ip", f"tcp:{port}")))
               for grant in grants)


policy = json.loads(Path("ops/obsidian/policy.example.hujson").read_text())
assert set(policy) == {"hosts", "tagOwners", "grants", "tests"}
assert policy["tagOwners"] == {vault: ["owner@example.com"]}
hosts = policy["hosts"]
assert len(set(map(ip_address, hosts.values()))) == len(hosts) == 12
for suffix, version in [("", 4), ("6", 6)]:
    for name in ("mac", "ios", "android", "peer", "ai", "service"):
        assert ip_address(hosts[name + suffix]).version == version

for mode in ("enroll", "sync"):
    grants = policy["grants"].copy()
    tests = json.loads(json.dumps(policy["tests"]))
    if mode == "sync":
        grants.append(mobile)
        for test in tests:
            if test["src"] in phones:
                test["deny"].remove("tag:vault:443")
                test["accept"] = ["tag:vault:443"]

    expected = {}
    for src in hosts:
        if src.startswith("service"):
            continue
        for port in (22, 443, 5984, 15984):
            expected[src, vault, port] = (
                src.startswith("mac") and port in (22, 443)
                or mode == "sync" and src in phones and port == 443)
    for suffix in ("", "6"):
        expected["peer" + suffix, "service" + suffix, 443] = True
        for port in (22, 443, 5984, 15984):
            expected[vault, "ai" + suffix, port] = False

    actual = {}
    for test in tests:
        assert test["proto"] == "tcp"
        for action in ("accept", "deny"):
            for target in test.get(action, []):
                dst, port = target.rsplit(":", 1)
                key = test["src"], dst, int(port)
                assert key not in actual
                actual[key] = action == "accept"
    assert actual == expected, mode
    for grant in grants:
        assert set(grant) == {"src", "dst", "ip"}
        for src in grant["src"]:
            for dst in grant["dst"]:
                for rule in grant["ip"]:
                    assert rule.startswith("tcp:")
                    assert expected[src, dst, int(rule[4:])]
    for key, want in expected.items():
        assert allows(grants, *key) == want, (mode, key)
    broken = grants + [wildcard]
    failures = {key for key, want in expected.items() if allows(broken, *key) != want}
    for src in phones:
        assert (src, vault, 22) in failures
        assert ((src, vault, 443) in failures) == (mode == "enroll")
    print(mode, len(expected), "passed,", len(failures), "wildcard failures detected")
PY
```

## Private acceptance gates · pending

1. In Tailscale's [policy validator](https://tailscale.com/docs/reference/syntax/policy-file)
   test the complete merged policy including existing ACLs, grants and
   tests. Use a non-saving validation operation. In each unsaved draft
   temporarily append `{"src":["*"],"dst":["*"],"ip":["*"]}` to grants.
   Require phone SSH denial assertions to fail for both families, plus
   phone HTTPS denials in Mac-only mode. Discard the unsafe drafts. Never
   save this control. Validate both clean drafts without saving. Require
   every assertion including unrelated permissions to pass. Review all
   other ports and protocols separately. Follow the [approval sequence](../../docs/obsidian/access.md).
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
