"""Private, synthetic ACP check for the disposable brain trial launcher only."""
from contextlib import ExitStack, contextmanager
import hashlib
import hmac
import ipaddress
import json
import os
from pathlib import Path
import re
import sys

import goose_e2e


def postboot(runtime):
    root = Path(__file__).resolve().parents[2]
    sys.path[:0] = [str(root / "brain/tools"), str(root / "shared")]
    try:
        import runtime as installer

        if installer.verified(runtime.parent) != runtime:
            raise ValueError
    finally:
        del sys.path[:2]

    sys.path[:0] = [str(runtime / "scripts"), str(runtime / "skills/setup-hetzner-brain/scripts")]
    try:
        import netboot_postboot as boot

        for module in (boot, boot.enrollment, boot.recovery, boot.goose_server):
            if not Path(module.__file__).resolve().is_relative_to(runtime):
                raise ValueError
        return boot
    finally:
        del sys.path[:2]


class Probe:
    def __init__(self, trial, server):
        self.trial = trial
        self.server = server

    def verify(self, run: Path, runtime: Path):
        try:
            local = Path.home().resolve() / ".local/state/cloud-server/brain-trials" / self.trial
            if (os.getenv("BRAIN_TRIAL") != self.trial or run.parent != local / "runs"
                    or run.resolve() != run or runtime.parent != local or self.server.chats):
                raise ValueError
            boot = postboot(runtime)
            with boot.recovery.exclusive(run / "run.lock"):
                ip, tls, pairing = self.pair(boot, run, runtime)
                self.server.peer = ip
                session = None
                for _ in range(2):
                    with goose_e2e.desktop(ip, 3284, tls, pairing) as request:
                        session = goose_e2e.turn(request, "/data/goose", session)
                if self.server.chats != [1, 3]:
                    raise ValueError
        except (Exception, SystemExit):
            raise SystemExit("Private trial check failed. Verify the original run, gateway and Goose pairing.") from None
        finally:
            self.server.peer = None

    def pair(self, boot, run, runtime):
        read = boot.recovery.private_read
        active = json.loads(read(runtime.parent / "active.json", 100_000))
        ledger = boot.recovery.load_ledger(run)
        inputs = read(run / "inputs.json", 100_000)
        public = run / "owner-ssh.pub"
        if not (active["run"] == str(run) and active["pin"] == ledger["runtime_rev"] == runtime.name
                and active["ledger"] == hashlib.sha256(read(run / "ledger.json", 1_000_000)).hexdigest()
                and active["identity"]["run_id"] == ledger["run_id"] == json.loads(inputs)["run_id"] == self.trial
                and ledger["inputs_sha256"] == hashlib.sha256(inputs).hexdigest()
                and ledger["method"] == "terraform-netboot" and ledger["stage"] == "setup-verified"
                and ledger["write_pending"] is None and ledger["setup_server"] is True and ledger["setup_resource_id"]
                and ledger["gateway_ip"] == self.server.server_address[0]
                and read(public, 4096) == (ledger["owner_ssh_public_key"] + "\n").encode()):
            raise ValueError

        ip, ssh = boot.endpoint(None, None, ledger)
        boot.enrollment.require_node(ledger["tailnet_node_id"], ip)
        password = boot.read_copies(run, ledger)["admin_password"]
        tls = boot.verify_setup(ip, ssh, public, password, ledger["boot_id"])
        if tls != ledger["tls_pin"]:
            raise ValueError
        pairing = boot.goose_server.verify(ip, tls, ssh, public, password=password)
        if (not hmac.compare_digest(hashlib.sha256(pairing.encode()).hexdigest(), ledger["pairing_sha256"])
                or boot.recovery.load_ledger(run) != ledger):
            raise ValueError
        return ip, tls, pairing


@contextmanager
def fixture(ip: str, token: str):
    trial = os.getenv("BRAIN_TRIAL", "")
    if not re.fullmatch("trial-[0-9a-f]{12}", trial) or not re.fullmatch("bg_[0-9a-f]{64}", token):
        raise SystemExit("Use a disposable trial and a synthetic gateway token.")
    with ExitStack() as stack:
        try:
            address = ipaddress.IPv4Address(ip)
            if str(address) != ip or ip == "100.100.100.100" or address not in ipaddress.IPv4Network("100.64.0.0/10"):
                raise ValueError
            server = stack.enter_context(goose_e2e.gateway(ip, 3000, token))
        except (OSError, ValueError):
            raise SystemExit("Cannot bind the private fixture on this Mac's tailnet address and port 3000.") from None
        yield Probe(trial, server)
