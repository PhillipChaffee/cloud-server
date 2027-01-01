"""Resolve the reviewed brain installer once. Recheck it offline before every use."""
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile

from server import digest, require

BRAIN = Path(__file__).resolve().parents[1]
OFFICIAL = "https://github.com/PhillipChaffee/personal-ai-setup.git"
PIN = "3e5cecb46a9f25c520ba518c6d0c8ac794e51eba"
TREE = "1f3195851df0783b7b39ab7ad020dfd608f940539c0d075ba6f7f89b914d0389"


def git(root, *args):
    env = dict(PATH=os.environ["PATH"], HOME=str(root), GIT_CONFIG_GLOBAL=os.devnull,
               GIT_CONFIG_NOSYSTEM="1", GIT_NO_REPLACE_OBJECTS="1", GIT_TERMINAL_PROMPT="0")
    cmd = ["git", "-c", "core.hooksPath=/dev/null", "-c", "credential.helper=", *args]
    return subprocess.run(cmd, env=env, cwd=root, stdin=subprocess.DEVNULL, capture_output=True,
                          timeout=120, check=True, text=True).stdout.strip()


def tree_digest(root):
    checksum = hashlib.sha256()
    for path in sorted(root.rglob("*")):
        relative = path.relative_to(root)
        if relative.parts[0] == ".git":
            continue
        require(not path.is_symlink(), "Unexpected runtime link.")
        if not path.is_dir():
            mode = "x" if path.stat().st_mode & 0o100 else "-"
            checksum.update(f"{relative.as_posix()}\0{mode}{digest(path)}\n".encode())
    return checksum.hexdigest()


def check_release(root):
    require(root.is_dir() and root.resolve() == root and (root / ".git").is_dir()
            and not (root / ".git").is_symlink() and tree_digest(root) == TREE
            and git(root, "rev-parse", "HEAD") == PIN, "Installer changed. Restore the original pinned release.")
    module = root / "terraform/hetzner"
    for name in ("main.tf", "outputs.tf", ".terraform.lock.hcl"):
        data = (module / name).read_bytes()
        if name == "main.tf":
            data = data.replace(b"terraform {\n", b'terraform {\n  backend "local" {}\n', 1)
        require((BRAIN / "infra" / name).read_bytes() == data, "Brain module differs from the reviewed release.")

    assets = root / "skills/setup-hetzner-brain/assets"
    ops = BRAIN / "ops"
    require(digest(ops / "brain-ssh.service") == digest(assets / "brain-ssh.service"), "SSH unit changed.")


def verified(local: Path) -> Path:
    root = local / PIN
    check_release(root)
    return root


def prepare(local: Path, checkout: Path | None) -> Path:
    root = local / PIN
    if os.path.lexists(root):
        return verified(local)
    source = OFFICIAL
    if checkout is not None:
        require(checkout.is_absolute() and checkout.is_dir(), "Select an absolute trusted checkout.")
        source = str(checkout.resolve(strict=True))
    with tempfile.TemporaryDirectory(dir=local) as tmp:
        staging = Path(tmp)
        git(staging, "init", "--quiet", "--template=", "--object-format=sha1")
        git(staging, "fetch", "--quiet", "--no-tags", "--depth=1", source, PIN)
        git(staging, "checkout", "--quiet", "--detach", PIN)
        git(staging, "apply", str(BRAIN / "tools/storage.patch"), str(BRAIN / "tools/gateway.patch"))
        check_release(staging)
        staging.rename(root)
    return root
