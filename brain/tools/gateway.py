"""Build the public netboot payload for exactly one private inference destination."""
import gzip
import io
import ipaddress
from pathlib import Path
import tarfile

OPS = Path(__file__).resolve().parents[1] / "ops"


def address(value):
    try:
        ip = ipaddress.IPv4Address(value)
        if str(ip) == value and ip in ipaddress.IPv4Network("100.64.0.0/10") and value != "100.100.100.100":
            return value
    except ValueError:
        pass
    raise SystemExit("Supply the gateway's Tailscale IPv4 address with --gateway-ip.")


def bundle(archive, ip):
    gateway = address(ip).encode()
    files = {
        "config/goose/config.yaml": "goose/config.yaml",
        "config/goose/custom_providers/together.json": "goose/custom_providers/together.json",
        "scripts/vps/systemd/goose-serve.service": "goose-serve.service",
        "scripts/check-together.sh": "check-gateway",
        "scripts/goose.nft": "goose.nft",
    }
    raw = io.BytesIO()
    with tarfile.open(fileobj=io.BytesIO(archive)) as src, \
            tarfile.open(fileobj=raw, mode="w", format=tarfile.USTAR_FORMAT) as dest:
        for item in src:
            if item.name in files:
                continue
            data = src.extractfile(item).read()
            if item.name == "scripts/setup-brain.sh":
                data = data.replace(b"TOGETHER_API_KEY", b"BRAIN_GATEWAY_TOKEN")
                data = data.replace(b"Together API key", b"Agent Gateway token")
                item.size = len(data)
            dest.addfile(item, io.BytesIO(data))
        for name, path in files.items():
            data = (OPS / path).read_bytes().replace(b"@GATEWAY@", gateway)
            item = tarfile.TarInfo(name)
            item.size = len(data)
            item.mode = 0o755 if name.endswith(".sh") else 0o644
            dest.addfile(item, io.BytesIO(data))
    return gzip.compress(raw.getvalue(), compresslevel=9, mtime=0)
