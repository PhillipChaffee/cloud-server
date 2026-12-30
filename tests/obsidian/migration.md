# Offline migration rehearsal

Use Python 3.9+ from the repository root. Create a private empty directory
with `mktemp -d /private/tmp/vault-migration.XXXXXXXX` for **each** run.
Substitute its printed absolute path for PATH_HERE. First keep `--missing`
and expect exit 1 with `STOP copy mismatch` before any upload. Then omit
that flag with a fresh directory and expect exit 0 and the final PASS.
The fixture uses only synthetic local files. It simulates provider status,
sync ownership, restoration and Fetch. It cannot prove those live gates.

```bash
awk '/^```python$/{p=1;next} /^```$/{p=0} p' tests/obsidian/migration.md |
  python3 -I - PATH_HERE --missing
```

## Manifest functions

For the [migration guide](../../docs/obsidian/migration.md) use only this
first Python block in a private local interpreter. Errors always stop the
check. Preserve exact relative names for comparison. Check collisions on
directory names too, even if the filesystem would merge them on copy.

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
from unittest.mock import Mock

work = Path(sys.argv[1])
if not work.is_absolute() or work.is_symlink() or any(work.iterdir()):
    raise SystemExit("use a fresh absolute directory")

source = work / "source"
(source / ".obsidian").mkdir(parents=True)
(source / ".obsidian/local.json").write_text("{}")
(source / "note.md").write_text("![[photo.bin]]")
(source / "photo.bin").write_bytes(b"\x00\xff")
restored = shutil.copytree(source, work / "restore")
copy = shutil.copytree(source, work / "copy")
ready = dict(downloaded=True, exclusive=True)
full = manifest(source, **ready)
compare(full, manifest(restored, **ready), "restore")
(copy / "photo.bin").unlink()
if "--missing" in sys.argv:
    compare(full, manifest(copy, **ready), "copy")
    raise RuntimeError("missing file accepted")


def reject(operation, reason):
    try:
        operation()
    except (ValueError, SystemExit) as error:
        if str(error) == reason:
            return
        raise
    raise RuntimeError("accepted " + reason)


reject(lambda: compare(full, manifest(copy, **ready), "copy"), "STOP copy mismatch")
(copy / "photo.bin").write_bytes(b"\x00\xfe")
reject(lambda: compare(full, manifest(copy, **ready), "copy"), "STOP copy mismatch")
shutil.copyfile(source / "photo.bin", copy / "photo.bin")
for field in ready:
    reject(lambda: manifest(copy, **{**ready, field: False}),
           "download or sync ownership unresolved")
dataless = Mock(spec=Path)
dataless.name = "vault"
dataless.is_symlink.return_value = False
dataless.lstat.return_value.st_flags = 0x40000000
reject(lambda: manifest(dataless, **ready), "placeholder")
dataless.iterdir.assert_not_called()
placeholder_root = work / ".vault.icloud"
placeholder_root.mkdir()
reject(lambda: manifest(placeholder_root, **ready), "placeholder")
placeholder = copy / ".photo.bin.icloud"
placeholder.touch()
reject(lambda: manifest(copy, **ready), "placeholder")
placeholder.unlink()
reject(lambda: check_names(["é.md", "e\u0301.md"]), "path collision")
reject(lambda: check_names(["Notes", "notes"]), "path collision")
compare(full, manifest(copy, **ready), "copy")
expected = {name: full[name] for name in ("note.md", "photo.bin")}
fetch = shutil.copytree(copy, work / "fetch")
(fetch / ".obsidian/local.json").write_text('{"local":true}')
reject(lambda: compare(full, manifest(fetch, **ready), "restore"),
       "STOP restore mismatch")
compare(expected, manifest(fetch, **ready, selected=True), "Fetch")
(fetch / "unexpected.md").touch()
reject(lambda: compare(expected, manifest(fetch, **ready, selected=True), "Fetch"),
       "STOP Fetch mismatch")
(copy / "note.md").write_text("unsynced edit")
edits = shutil.copytree(copy, work / "saved-edits")
compare(manifest(copy, **ready), manifest(edits, **ready), "saved edits")
rollback = shutil.copytree(restored, work / "rollback")
compare(full, manifest(rollback, **ready), "rollback")
compare(full, manifest(source, **ready), "source")
print("PASS full restore, copy, selected Fetch, stop cases and rollback")
```

Before approval rehearse the [rollback](../../docs/obsidian/migration.md)
with a dummy offline edit. Require its separate recovery and an unchanged
source. Phone edits and the scheduled backup remain live acceptance checks.
