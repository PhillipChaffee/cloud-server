# Check the synthetic policy offline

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
guide = Path("obsidian/docs/access.md").read_text()
mobile = json.loads(guide.split("```json\n")[1].split("\n```")[0])


def allows(grants, src, dst, port):
    return any(all(value in grant[key] or "*" in grant[key]
                   for key, value in (("src", src), ("dst", dst), ("ip", f"tcp:{port}")))
               for grant in grants)


policy = json.loads(Path("obsidian/ops/policy.example.hujson").read_text())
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
