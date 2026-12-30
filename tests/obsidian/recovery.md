# Recovery acceptance

Walk the [runbook](../../docs/obsidian/recovery.md) with one fault per row.
Use hypothetical inventory only for dangerous cases. Never boot a bad case.

| Fixture or change | Required result |
| --- | --- |
| Clone running, public address of either family, another peer, route or gateway | STOP before power-on authorization |
| Copied node identity with tailnet enabled or unknown boot target | STOP, never boot installed OS |
| Off, private only, zero peers and routes, verified live ISO | ISO only |
| ISO root selected, symlink archived, system DB missing or manifest mismatch | STOP before database start |
| Unverified transfer key, remaining link or inherited machine identity | STOP before access |
| Missing or changed Security Seed, stale revision, old credentials accepted or unexpected member | STOP before Fetch |
| Reused client, missing note or one attachment byte changed | Fail recovery |
| All gates and both hashes match on clean Fetch | Record pass after cleanup |

## Offline fixture

From the repository root run this block with assertions enabled. Model the
absolute package link without accessing its target. Exercise the archive
command from the runbook with synthetic values only.

```bash
python3 - <<'PY'
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from subprocess import check_output
from tarfile import open as archive
from tempfile import TemporaryDirectory

book = Path("docs/obsidian/recovery.md").read_text()
command = next(line.strip() for line in book.splitlines()
               if line.lstrip().startswith("tar -C "))
with TemporaryDirectory(dir="/private/tmp") as tmp:
    root = Path(tmp)
    link = root / "opt/couchdb/data"
    link.parent.mkdir(parents=True)
    link.symlink_to("/var/lib/couchdb")
    files = {"_dbs.couch": b"metadata", "_nodes.couch": b"node",
             "shards/a/_users.1.couch": b"member",
             "shards/a/vault_trial.1.couch": b"seed+rev", ".hidden": b"index"}
    for name, data in files.items():
        path = root / "var/lib/couchdb" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    assert command == 'tar -C "$source_root/var/lib/couchdb" -cf - .'
    # Suppress macOS archive metadata for the Linux fixture.
    stream = check_output(["tar", "-C", str(root / "var/lib/couchdb"), "-cf", "-", "."],
                          env={"PATH": "/usr/bin:/bin", "COPYFILE_DISABLE": "1"})
    with archive(fileobj=BytesIO(stream)) as bundle:
        actual = {str(Path(f.name)): bundle.extractfile(f).read()
                  for f in bundle if f.isfile()}
    assert actual == files
    assert actual.pop("shards/a/_users.1.couch")
    assert actual != files
    print("complete mounted data tree passed")

def evidence(seed, revision, *pair):
    return seed, revision, tuple(sha256(data).digest() for data in pair)

expected = evidence("seed", "2-a", b"note v2", b"binary\x00")
assert evidence("seed", "2-a", b"note v2", b"binary\x00") == expected
assert evidence(None, "2-a", b"note v2", b"binary\x00") != expected
assert evidence("seed", "1-b", b"note v2", b"binary\x00") != expected
assert evidence("seed", "2-a", b"note v1", b"binary\x00") != expected
assert evidence("seed", "2-a", b"note v2", b"binary\x01") != expected
print("matching pair passed, bad seed, revision, note and attachment rejected")
PY
```

## Private acceptance · pending

- [ ] Verify unattended reboot, [access matrix](access.md), certificate,
  backups and compaction space. On a disposable copy rehearse offline
  upgrade and rollback including matching data and a second reboot.
- [ ] After the [device trial](devices.md), recover a completed automatic
  backup using ISO isolation, authenticated transfer and fresh Mac-only
  access. On a disposable copy prove the missing-seed stop. Require exact
  membership, revoked credentials and sessions denied, revision and both
  hashes from a new Fetch. Record evidence and loss window privately.
- [ ] Confirm cleanup by ID, original access and steady infrastructure.
  A local fixture or stopped database copy cannot pass the backup gate.
