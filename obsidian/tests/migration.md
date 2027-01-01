# Offline migration rehearsal

At root use Python 3.9+. Replace PATH_HERE each run with fresh
`mktemp -d /private/tmp/vault-migration.XXXXXXXX` output.
Expect `STOP copy mismatch` (exit 1 before upload). Omit `--missing`
for PASS (exit 0). Verify simulated download, ownership, restore and
Fetch separately live.

```bash
awk '/^```python$/{p=1;next} /^```$/{p=0} p' obsidian/tests/migration.md |
  python3 -I - PATH_HERE --missing
```

## Manifest functions

For [migration](../docs/migration.md), load only this first block
privately. Stop on errors. Match exact paths and check collisions
including directories before copying.

```python
import hashlib
import unicodedata
from pathlib import Path


def check_names(names):
    keys = {unicodedata.normalize("NFC", n.casefold()) for n in names}
    if len(keys) != len(names):
        raise ValueError("path collision")


def manifest(root, *, downloaded, exclusive, selected=False):
    if not downloaded or not exclusive:
        raise ValueError("download or sync ownership unresolved")
    result = {}

    def check_local(path):
        flags = getattr(path.lstat(), "st_flags", 0)
        if flags & 0x40000000 or path.name.endswith(".icloud"):
            raise ValueError("placeholder")
        if path.is_symlink():
            raise ValueError("link")

    def visit(directory):
        entries = list(directory.iterdir())
        check_names([entry.name for entry in entries])
        for entry in entries:
            check_local(entry)
            local_settings = directory == root and entry.name == ".obsidian"
            if selected and local_settings and entry.is_dir():
                continue
            if entry.is_dir():
                visit(entry)
            elif entry.is_file():
                digest = hashlib.sha256()
                with entry.open("rb") as stream:
                    for chunk in iter(lambda: stream.read(1048576), b""):
                        digest.update(chunk)
                result[entry.relative_to(root).as_posix()] = digest.hexdigest()
            else:
                raise ValueError("special file")

    check_local(root)
    if not root.is_dir():
        raise ValueError("invalid root")
    visit(root)
    if not result:
        raise ValueError("empty vault")
    return result


def compare(expected, actual, label):
    if expected != actual:
        raise SystemExit("STOP " + label + " mismatch")
```

## Synthetic cases

```python
import shutil
import sys
from functools import partial
from unittest.mock import Mock

work = Path(sys.argv[1])
if not work.is_absolute() or work.is_symlink() or any(work.iterdir()):
    raise SystemExit("use a fresh absolute directory")

source = work / "source"
settings = ".obsidian/local.json"
(source / settings).parent.mkdir(parents=True)
(source / settings).write_text("{}")
(source / "note.md").write_text("![[photo.bin]]")
(source / "photo.bin").write_bytes(b"\x00\xff")
restored = shutil.copytree(source, work / "restore")
copy = shutil.copytree(source, work / "copy")
scan = partial(manifest, downloaded=True, exclusive=True)
full = scan(source)


def reject(reason, operation, *args, **kwargs):
    try:
        operation(*args, **kwargs)
    except (ValueError, SystemExit) as error:
        if str(error) == reason:
            return
        raise
    raise RuntimeError("accepted " + reason)


def mismatch(label, actual, expected=full):
    reject("STOP " + label + " mismatch", compare, expected, actual, label)


compare(full, scan(restored), "restore")
photo = copy / "photo.bin"
photo.unlink()
if "--missing" in sys.argv:
    compare(full, scan(copy), "copy")
    raise RuntimeError("missing file accepted")
mismatch("copy", scan(copy))
photo.write_bytes(b"\x00\xfe")
mismatch("copy", scan(copy))
shutil.copyfile(source / "photo.bin", photo)
for field in ("downloaded", "exclusive"):
    reject("download or sync ownership unresolved", scan, copy, **{field: False})

dataless = Mock(spec=Path)
dataless.name = "vault"
dataless.is_symlink.return_value = False
dataless.lstat.return_value.st_flags = 0x40000000
reject("placeholder", scan, dataless)
dataless.iterdir.assert_not_called()
root = work / ".vault.icloud"
root.mkdir()
reject("placeholder", scan, root)
placeholder = copy / ".photo.bin.icloud"
placeholder.touch()
reject("placeholder", scan, copy)
placeholder.unlink()
for pair in (["é.md", "e\u0301.md"], ["Notes", "notes"]):
    reject("path collision", check_names, pair)
compare(full, scan(copy), "copy")

expected = {name: full[name] for name in ("note.md", "photo.bin")}
fetch = shutil.copytree(copy, work / "fetch")
(fetch / settings).write_text('{"local":true}')
mismatch("restore", scan(fetch))
compare(expected, scan(fetch, selected=True), "Fetch")
(fetch / "unexpected.md").touch()
mismatch("Fetch", scan(fetch, selected=True), expected)
(copy / "note.md").write_text("unsynced edit")
edits = shutil.copytree(copy, work / "saved-edits")
compare(scan(copy), scan(edits), "saved edits")
rollback = shutil.copytree(restored, work / "rollback")
compare(full, scan(rollback), "rollback")
compare(full, scan(source), "source")
print("PASS full restore, copy, selected Fetch, stop cases and rollback")
```

Before approval [rehearse rollback](../docs/migration.md). Recover a dummy
offline edit separately. Verify unchanged source, live phone edits and
scheduled backup.
