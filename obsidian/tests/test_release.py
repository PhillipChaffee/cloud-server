"""Exercise the saved-plan gate with synthetic private files."""
import copy
from datetime import datetime, timezone
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from obsidian.tools import release

SERVER = "hcloud_server.sync"
FIREWALL = "hcloud_firewall.sync"
PROVIDER = "registry.terraform.io/hetznercloud/hcloud"
KEY = "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIOQ8Tk7WHq7oHlSduIq/hldRxnBXb+mbj8D2TwuROzkN example"


def rules(ip):
    return [dict(direction="out", protocol=protocol, port=port, source_ips=[],
                 description="", destination_ips=[f"192.0.2.{host}/32"])
            for protocol, port, host in (("tcp", "443", ip), ("tcp", "53", 53),
                                         ("udp", "53", 53), ("udp", "123", 123))]


def fixture(mode):
    create = mode == "create"
    labels = dict(revision="aabbccddeeff", run_id="0" * 32, owner="obsidian")
    build = dict(name="vault", builder_type="hcloud", artifact_id="111",
                 packer_run_uuid="build", custom_data=dict(labels, digest="a" * 64))
    manifest = dict(builds=[build], last_run_uuid="build")
    hosts = dict(dns=["192.0.2.53/32"], https=["192.0.2.10/32"], ntp=["192.0.2.123/32"])
    key = dict(id=222, public_key=KEY, fingerprint="35:ed:58:3d:d4:39:83:d6:54:1f:af:ef:be:33:c0:4d")
    inputs = dict(image_id="111", key_id="222", key_fingerprint=key["fingerprint"],
                  revision=labels["revision"], run_id=labels["run_id"],
                  initial_endpoints=hosts, egress=hosts)
    image = dict(id=111, architecture="x86", labels=labels, type="snapshot", deleted=None,
                 protection=dict(delete=True), disk_size=40, status="available")
    kind = dict(name="cx23", cores=2, memory=4, disk=40, cpu_type="shared", architecture="x86",
                locations=[dict(name="hel1", available=True, deprecation=None)])
    inv = dict(approved_digest="a" * 64, approved_project_id="12", observed_project_id="12", quota_ok=True,
               captured_at=datetime.now(timezone.utc).isoformat(), release=None,
               image=image, ssh_keys=[key], server_type=kind, servers=[], firewalls=[])
    server = dict(name="node-01", image="111", ssh_keys=["222"], location="hel1",
                  server_type="cx23", backups=True, delete_protection=True, rebuild_protection=True,
                  network=[], ignore_remote_firewall_ids=False, user_data="NqGevDyaetRHQh+0fTVs8Hk7D7Y=",
                  public_net=[dict(ipv4_enabled=True, ipv6_enabled=False)])
    firewall = dict(name="node-01", apply_to=[], rule=rules(10))
    if not create:
        inv.update(release=dict(server_id="41", firewall_id="42", image_id="111", digest="a" * 64,
                                initial_endpoints=hosts, user_data=server["user_data"]),
                   servers=[dict(id=41, name="node-01", backup_window="22-02",
                                 protection=dict(delete=True, rebuild=True),
                                 location=dict(name="hel1"), server_type=dict(name="cx23"),
                                 status="running", image=image, private_net=[],
                                 public_net=dict(ipv4=dict(blocked=False), ipv6=None, firewalls=[dict(id=42, status="applied")]))],
                   firewalls=[dict(id=42, name="node-01", applied_to=[dict(type="server", server=dict(id=41))],
                                   rules=rules(11 if mode == "refresh" else 10))])
        server.update(id="41", firewall_ids=[42])
        firewall.update(id="42", apply_to=[dict(server=41, label_selector="")])
    prior = [dict(mode="data", address="data.hcloud_" + address, values=data)
             for address, data in (("image.release", image), ("ssh_key.admin", key), ("ssh_key.pinned", key))]
    changes, planned = [], []
    for address, after in ((SERVER, server), (FIREWALL, firewall)):
        before = None if create else copy.deepcopy(after)
        action = "create" if create else "no-op"
        unknown = dict(id=True) if create else {}
        if create and address == SERVER:
            unknown.update(firewall_ids=True, public_net=[dict(ipv4=True, ipv6=True)])
        if address == FIREWALL and mode == "refresh":
            before["rule"] = rules(11)
            action = "update"
        resource = dict(address=address, mode="managed", provider_name=PROVIDER)
        if before:
            prior.append(dict(resource, values=before))
        planned.append(dict(resource, values=after))
        changes.append(dict(resource, change=dict(actions=[action], before=before, after=after,
                                                 after_unknown=unknown)))
    refs = dict(references=[FIREWALL + ".id", FIREWALL])
    config = dict(provider_config=dict(hcloud=dict(full_name=PROVIDER, version_constraint="1.72.0")),
                  root_module=dict(resources=[dict(address=SERVER, expressions=dict(firewall_ids=refs)),
                                              dict(address=FIREWALL)]))
    plan = dict(timestamp=inv["captured_at"], terraform_version="1.16.2", format_version="1.2", complete=True, errored=False,
                applyable=mode != "steady", checks=[dict(status="pass")], configuration=config,
                variables={k: dict(value=v) for k, v in inputs.items()},
                prior_state=dict(values=dict(root_module=dict(resources=prior))),
                planned_values=dict(root_module=dict(resources=planned)), resource_changes=changes)
    return dict(manifest=manifest, inventory=inv, plan=plan, **{"vault.tfvars": inputs})


def archive(plan):
    root = Path("obsidian/infra")
    files = {"tfconfig/m-/" + p.name: p.read_bytes() for p in root.glob("*.tf")}
    files["tfconfig/modules.json"] = b'[{"Key":"","Dir":"."}]'
    files[".terraform.lock.hcl"] = (root / ".terraform.lock.hcl").read_bytes()
    files.update(dict.fromkeys(("tfstate", "tfstate-prev"), b"fixture"))
    files["tfplan"] = json.dumps(plan, sort_keys=True).encode()
    return files


def terraform_stub(path, version, fail_show):
    root = Path("obsidian/infra").resolve()
    cli = path.parent / "terraform"
    cli.write_text(f"""#!{sys.executable} -I
import json, os, sys, zipfile
assert not any(name.startswith(("TF_LOG", "TF_CLI_ARGS", "HCLOUD")) for name in os.environ)
if sys.argv[1:] == ["version", "-json"]:
    print(json.dumps(dict(terraform_version={version!r})))
else:
    assert sys.argv[1:] == ["-chdir={root}", "show", "-json", "{path.resolve()}"]
    with zipfile.ZipFile(sys.argv[-1]) as saved:
        sys.stdout.buffer.write(saved.read("tfplan"))
    if {fail_show!r}:
        sys.exit("private diagnostic")
""")
    cli.chmod(0o700)


class Plan(unittest.TestCase):
    def test_pinned_release(self):
        self.assertFalse(release.permitted("refresh", {SERVER: ["delete", "create"]}))
        self.assertFalse(release.permitted("steady", {SERVER: ["create"]}))
        self.assertTrue(release.permitted("steady", {}))

    def check(self, mode, files, valid=False, entries=None, version="1.16.2", fail_show=False):
        with tempfile.TemporaryDirectory() as directory:
            for name, body in files.items():
                Path(directory, name + ".json").write_text(json.dumps(body))
            path = Path(directory, "steady.plan" if mode == "steady" else "vault.plan")
            if entries == "broken":
                path.write_bytes(b"damaged")
            else:
                with zipfile.ZipFile(path, "w") as saved:
                    for name, content in archive(files["plan"]).items() if entries is None else entries:
                        saved.writestr(name, content)
            if version:
                terraform_stub(path, version, fail_show)
            env = {"PATH": directory, "TF_LOG": "TRACE", "TF_CLI_ARGS_show": "-help", "HCLOUD_TOKEN": "fixture"}
            result = subprocess.run([sys.executable, "-B", release.__file__, "check", ".", mode],
                                    cwd=directory, capture_output=True, env=env, timeout=10)
            self.assertEqual(result.returncode, 0 if valid else 1, result.stderr)
            self.assertEqual(result.stdout, b"")
            self.assertEqual(result.stderr, b"" if valid else b"release rejected\n")

    def test_valid(self):
        for mode in ("create", "steady", "refresh"):
            with self.subTest(mode=mode):
                self.check(mode, fixture(mode), True)

    def test_swapped_plan(self):
        files = fixture("refresh")
        other = copy.deepcopy(files)
        other["vault.tfvars"]["egress"] = dict(other["vault.tfvars"]["egress"], https=["192.0.2.20/32"])
        other["plan"]["variables"]["egress"]["value"] = other["vault.tfvars"]["egress"]
        other["plan"]["resource_changes"][1]["change"]["after"]["rule"] = rules(20)
        self.check("refresh", other, True)
        self.check("refresh", files, entries=archive(other["plan"]).items())

    def test_failed_show(self):
        self.check("create", fixture("create"), fail_show=True)
        self.check("create", fixture("create"), version="1.16.1")
        self.check("create", fixture("create"), version=None)
        files = fixture("create")
        entries = archive(files["plan"])
        duplicate = b'{"complete":false,' + entries["tfplan"][1:]
        for output in (b"private diagnostic", duplicate):
            self.check("create", files, entries={**entries, "tfplan": output}.items())

    def test_report_changes_json_type(self):
        files = fixture("create")
        entries = archive(files["plan"])
        files["plan"]["complete"] = 1
        self.check("create", files, entries=entries.items())

    def test_timeout(self):
        version = subprocess.CompletedProcess([], 0, stdout=b'{"terraform_version":"1.16.2"}')
        with patch("subprocess.run", side_effect=[version, subprocess.TimeoutExpired("terraform", 20)]) as run:
            with self.assertRaises(subprocess.TimeoutExpired):
                release.show_plan(Path("vault.plan").absolute())
            self.assertLessEqual(sum(call.kwargs["timeout"] for call in run.call_args_list), 30)

    def test_saved_config(self):
        # Terraform reports identical references for both expressions.
        main = "tfconfig/m-/main.tf"
        evidence = fixture("create")
        files = archive(evidence["plan"])
        wrong = files[main].replace(b"[hcloud_firewall.sync.id]", b"[hcloud_firewall.sync.id + 1]")
        self.assertNotEqual(files[main], wrong)
        for name, content in ((main, wrong), ("tfconfig/m-/more.tf", b""),
                              ("tfconfig/m-/override.tf.json", b"{}")):
            with self.subTest(name=name):
                self.check("create", evidence, entries={**files, name: content}.items())
        with self.assertWarnsRegex(UserWarning, "Duplicate name"):
            self.check("create", evidence, entries=[*files.items(), (main, files[main])])
        self.check("steady", fixture("steady"), entries="broken")

    def test_rejected(self):
        for mode, path, value in [
            ("create", "manifest last_run_uuid", "stale"),
            ("create", "manifest builds 0 artifact_id", "0111"),
            ("create", "inventory observed_project_id", "13"),
            ("create", "inventory quota_ok", False),
            ("create", "inventory approved_digest", "b" * 64),
            ("create", "inventory ssh_keys 0 fingerprint", "bad"),
            ("create", "plan configuration provider_config hcloud expressions", {"endpoint": "bad"}),
            ("create", "plan resource_changes 0 change after_unknown firewall_ids", False),
            ("create", "plan resource_changes 0 change after_unknown image", True),
            ("create", "plan resource_changes 0 change after image", "999"),
            ("create", "inventory image status", "creating"),
            ("create", "inventory image deleted", "yesterday"),
            ("create", "inventory image disk_size", 41),
            ("create", "inventory server_type locations 0 available", False),
            ("create", "inventory servers", [{"id": 41}]),
            ("create", "inventory release", {}),
            ("create", "inventory captured_at", "2000-01-01T00:00:00Z"),
            ("create", "vault.tfvars initial_endpoints dns", ["100.64.0.1/32"]),
            ("create", "plan configuration root_module resources 0 provisioners", [{"type": "local-exec"}]),
            ("create", "plan configuration root_module resources 1 provisioners", [{"type": "local-exec"}]),
            ("create", "plan configuration root_module resources 0 expressions firewall_ids", {}),
            ("create", "plan resource_changes 0 change after_unknown public_net", [{"ipv6_enabled": True}]),
            ("create", "plan resource_changes 0 change after delete_protection", False),
            ("create", "plan resource_changes 0 change after user_data", "private"),
            ("create", "plan resource_changes 0 change importing", {}),
            ("create", "plan resource_changes 0 previous_address", SERVER),
            ("create", "plan resource_changes 0 change actions", ["forget"]),
            ("create", "plan complete", False),
            ("create", "plan resource_drift", [{}]),
            ("steady", "plan prior_state values root_module resources", []),
            ("steady", "inventory release digest", "b" * 64),
            ("steady", "inventory release user_data", "bad"),
            ("steady", "inventory servers 0 protection rebuild", False),
            ("refresh", "plan resource_changes 0 change actions", ["delete", "create"]),
            ("refresh", "plan resource_changes 0 change actions", ["create", "delete"]),
            ("refresh", "plan resource_changes 1 change before rule 0 port", "22"),
            ("refresh", "plan resource_changes 1 change after name", "other"),
        ]:
            with self.subTest(mode=mode, path=path, value=value):
                files = fixture(mode)
                node = files
                *parts, field = path.split()
                for part in parts:
                    node = node[int(part) if part.isdigit() else part]
                node[field] = value
                self.check(mode, files)
