# Check the database archive offline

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

book = Path("obsidian/docs/recovery-transfer.md").read_text()
command = next(line.strip() for line in book.splitlines()
               if line.lstrip().startswith("tar -C "))
with TemporaryDirectory() as tmp:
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
