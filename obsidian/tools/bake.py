"""Prepare a private Packer run and verify its manually relayed console line."""
import base64
import hashlib
import io
import json
import os
from pathlib import Path
import re
import secrets
import stat
import subprocess
import sys
import tarfile
import time

ROOT = Path(__file__).resolve().parents[1]
GROUPS = {
    "host": "bootstrap guard.nft guard.service transport tailscaled.conf sshd.conf",
    "db": "configure local.ini isolation.conf bridge.socket bridge.service check-namespace members.py",
}
VARS = "build.pkrvars.hcl"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def bundle(root):
    paths = [Path("image") / name for name in ("stage", "seal", "packages.lock.json")]
    for group, names in GROUPS.items():
        directory = Path("ops") / group
        require({p.name for p in (root / directory).iterdir()} == set(names.split()),
                f"missing or unexpected assets under {directory}, including required members.py in db")
        paths.extend(directory / name for name in names.split())
    output = io.BytesIO()
    with tarfile.open(fileobj=output, mode="w:xz", format=tarfile.USTAR_FORMAT) as archive:
        for path in paths:
            source = root / path
            require(source.resolve() == source and source.is_file(), f"missing or linked {path}")
            # The guest expects image/obsidian and ops/obsidian under /run/vault-build.
            kind, *parts = path.parts
            entry = tarfile.TarInfo(Path(kind, "obsidian", *parts).as_posix())
            entry.size = source.stat().st_size
            with source.open("rb") as content:
                archive.addfile(entry, content)
    return output.getvalue()


def private(directory):
    info = directory.lstat()
    require(stat.S_ISDIR(info.st_mode) and info.st_uid == os.getuid() and not info.st_mode & 0o077,
            "use an owner-only run directory")
    path = directory.resolve()
    require(re.fullmatch(r"/[a-zA-Z0-9_./-]+", str(path)), "invalid run path")
    return path


def prepare(directory, root=ROOT):
    directory = private(directory)
    config = directory / "build.json"
    require(set(directory.iterdir()) == {config} and not config.is_symlink() and config.is_file(),
            "use a fresh directory with only build.json")
    values = json.loads(config.read_text())
    require(isinstance(values, dict) and set(values) == {"base_image_id", "build_firewall_id", "revision"}
            and all(isinstance(v, str) for v in values.values()), "invalid build.json")
    for key in ("base_image_id", "build_firewall_id"):
        require(re.fullmatch("[1-9][0-9]*", values[key]), f"invalid {key}")
    require(re.fullmatch("[0-9a-f]{12}", values["revision"]), "invalid revision")
    payload = bundle(root)
    values.update(run_id=secrets.token_hex(16), digest=hashlib.sha256(payload).hexdigest(),
                  run_dir=str(directory))
    data = (root / "image/build.yaml.tftpl").read_text()
    data = data.replace("@RUN@", values["run_id"]).replace("@BASE@", values["base_image_id"])
    data = data.replace("@DIGEST@", values["digest"]).replace("@BUNDLE@", base64.b64encode(payload).decode())
    require(len(data.encode()) <= 32768, "user-data exceeds 32 KiB")
    with (directory / "user-data").open("x") as file:
        file.write(data)
    with (directory / VARS).open("x") as file:
        for key, value in values.items():
            print(key, "=", json.dumps(value), file=file)


def matches(line, run, server, digest):
    expected = f"PASS {run} {server} {digest}"
    return line in (expected, expected + "\n")


def stop_builder(server, values):
    labels = dict(owner="obsidian", run_id=values["run_id"], revision=values["revision"])

    def verify(status):
        raw = subprocess.check_output(["hcloud", "server", "describe", server, "-o", "json"], timeout=15)
        current = json.loads(raw)
        require(current["id"] == int(server) and current["name"] == "build-" + values["run_id"]
                and current["labels"] == labels and current["status"] == status,
                f"expected matching {status} builder")

    verify("running")
    # Plugin 1.9.0 waits for the ACPI request, which can finish before power-off.
    subprocess.check_output(["hcloud", "server", "shutdown", "--wait", "--wait-timeout", "20s", server],
                            timeout=25)
    verify("off")


def wait(directory, server):
    directory = private(directory)
    require(re.fullmatch("[1-9][0-9]*", server), "invalid builder ID")
    variables = directory / VARS
    values = {}
    for line in variables.read_text().splitlines():
        key, value = line.split(" = ")
        values[key] = json.loads(value)
    require(values["run_dir"] == str(directory), "wrong run directory")
    require(re.fullmatch("[a-f0-9]{32}", values["run_id"])
            and re.fullmatch("[a-f0-9]{64}", values["digest"]), "invalid receipt parameters")
    receipt = directory / "receipt"
    deadline = time.monotonic() + 1200
    while (remaining := deadline - time.monotonic()) > 0:
        require(not os.path.lexists(directory / "manifest.json"), "existing manifest")
        try:
            info = receipt.lstat()
        except FileNotFoundError:
            time.sleep(min(5, remaining))
            continue
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1
                and info.st_mtime_ns >= variables.stat().st_mtime_ns, "stale or invalid receipt")
        with os.fdopen(os.open(receipt, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK), "rb") as file:
            require(os.path.samestat(info, os.fstat(file.fileno())), "changed receipt")
            line = file.read(256).decode("ascii")
        require(matches(line, values["run_id"], server, values["digest"]), "invalid receipt")
        if time.monotonic() >= deadline:
            break
        accepted = directory / "receipt.accepted"
        require(not os.path.lexists(accepted), "receipt already accepted")
        stop_builder(server, values)
        accepted.touch(exist_ok=False)
        return
    raise TimeoutError("no matching seal within 20 minutes")


if __name__ == "__main__":
    os.umask(0o077)
    if len(sys.argv) == 3 and sys.argv[1] == "prepare":
        prepare(Path(sys.argv[2]))
    elif len(sys.argv) == 4 and sys.argv[1] == "wait":
        wait(Path(sys.argv[2]), sys.argv[3])
    else:
        sys.exit("usage: bake.py prepare DIR | bake.py wait DIR SERVER_ID")
