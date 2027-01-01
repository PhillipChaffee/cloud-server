import argparse
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile


def check(services, home):
    drive = home / "Library/CloudStorage/ProtonDrive-fixture"
    tools = home / "bin"
    tools.mkdir()
    (tools / "python3").symlink_to(sys.executable)
    (tools / "dirname").symlink_to(shutil.which("dirname"))
    env = dict(HOME=str(home), PATH=str(tools), PROTON_DRIVE_ROOT=str(drive), CI="true")
    states = {name: drive / "cloud-server" / name / "terraform.tfstate" for name in services}
    for path in states.values():
        path.parent.mkdir(parents=True)

    for broken in [None, *services]:
        if broken:
            states[broken].write_bytes(b"invalid")
        before = set(home.rglob("*"))
        for name in services:
            result = subprocess.run(["./server", "status", name], env=env, capture_output=True,
                                    stdin=subprocess.DEVNULL, timeout=15)
            if result.returncode != int(name == broken) or b"Traceback" in result.stderr:
                raise SystemExit(f"Unexpected status for {name} with invalid state for {broken or 'none'}.")
            if set(home.rglob("*")) != before or (broken and states[broken].read_bytes() != b"invalid"):
                raise SystemExit(f"Status changed the fixture for {name}.")
        if broken:
            states[broken].unlink()
    print("Offline state isolation passed for", ", ".join(services))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Check service isolation from the cloud-server root.")
    parser.add_argument("services", nargs="+")
    names = parser.parse_args().services
    if len(set(names)) < 2 or any(not re.fullmatch(r"[a-z0-9][a-z0-9-]*", name) for name in names):
        parser.error("Supply at least two distinct service names.")
    os.umask(0o077)
    with tempfile.TemporaryDirectory() as tmp:
        check(names, Path(tmp).resolve())
