"""Check private evidence for one saved vault plan. Never contacts the provider."""
import base64
from datetime import datetime, timezone
import hashlib
import ipaddress
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import zipfile
import zlib

TERRAFORM_VERSION = "1.16.2"
SERVER = "hcloud_server.sync"
FIREWALL = "hcloud_firewall.sync"
PROVIDER = "registry.terraform.io/hetznercloud/hcloud"
TEMPLATE = Path(__file__).resolve().parents[2] / "infra/obsidian/first-boot.yaml.tftpl"
# Re-review the direct firewall ID assignment and both resource bodies before repinning.
MAIN_SHA256 = "8eda3b797fbeec1013c89e36e3c474dfdb3fcbdd16ee2294b3f4235596ee06d3"
PORTS = {("tcp", "443"): "https", ("tcp", "53"): "dns",
         ("udp", "53"): "dns", ("udp", "123"): "ntp"}


def permitted(mode: str, changes: dict[str, list[str]]) -> bool:
    return mode in ("create", "refresh", "steady") and changes == {
        "create": {SERVER: ["create"], FIREWALL: ["create"]},
        "refresh": {FIREWALL: ["update"]},
        "steady": {},
    }[mode]


def require(ok):
    if not ok:
        raise ValueError


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs))
    return result


def destinations(hosts):
    require(type(hosts) is list and hosts and len(set(hosts)) == len(hosts))
    for host in hosts:
        ip = ipaddress.IPv4Interface(host)
        require(host == str(ip) and ip.network.prefixlen == 32)
        require(not re.match(r"^(0|127|169\.254|100\.(6[4-9]|[7-9]\d|1[01]\d|12[0-7]))\.", host)
                and ip.ip.packed[0] < 224)
    return sorted(hosts)


def validate_inputs(values):
    require(set(values) == {"image_id", "key_id", "key_fingerprint", "revision", "run_id",
                            "initial_endpoints", "egress"})
    for field in ("image_id", "key_id"):
        require(re.fullmatch("[1-9][0-9]*", values[field]))
    require(re.fullmatch("[a-f0-9]{12}", values["revision"]))
    require(re.fullmatch("[a-f0-9]{32}", values["run_id"]))
    for field in ("initial_endpoints", "egress"):
        require(set(values[field]) == set(PORTS.values()))
        values[field] = {k: destinations(v) for k, v in values[field].items()}
    require(sum(len(values["egress"][k]) for k in PORTS.values()) <= 500)


def boot_hash(public_key, endpoints):
    body = TEMPLATE.read_text().replace("${jsonencode(public_key)}", json.dumps(public_key))
    body = body.replace("${jsonencode(endpoints)}", json.dumps(endpoints, sort_keys=True, separators=(",", ":")))
    require(len(body.encode()) <= 32768)
    # hcloud v1.72.0 stores base64sha1(user_data) in state.
    return base64.b64encode(hashlib.sha1(body.encode()).digest()).decode()


def fresh(timestamp):
    instant = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    require(0 <= (datetime.now(timezone.utc) - instant).total_seconds() <= 900)


def evidence(manifest, inv, values, data):
    fresh(inv["captured_at"])
    require(re.fullmatch("[1-9][0-9]*", inv["approved_project_id"]))
    require(inv["approved_project_id"] == inv["observed_project_id"] and inv["quota_ok"] is True)
    build, = manifest["builds"]
    require(build["name"] == "vault" and build["builder_type"] == "hcloud")
    require(build["packer_run_uuid"] == manifest["last_run_uuid"] and manifest["last_run_uuid"].strip())
    require(build["artifact_id"] == values["image_id"])
    labels = dict(owner="obsidian", revision=values["revision"], run_id=values["run_id"])
    require(re.fullmatch("[0-9a-f]{64}", inv["approved_digest"]))
    require(build["custom_data"] == dict(labels, digest=inv["approved_digest"]))
    image = inv["image"]
    for item in (image, data["data.hcloud_image.release"]):
        require(str(item["id"]) == values["image_id"] and item["labels"] == labels)
        require(item["architecture"] == "x86" and item["type"] == "snapshot")
    require(image["status"] == "available" and image["deleted"] is None and image["protection"]["delete"] is True)
    require(type(image["disk_size"]) in (float, int) and 0 < image["disk_size"] <= 40)
    kind = inv["server_type"]
    require((kind["name"], kind["architecture"], kind["cores"], kind["cpu_type"],
             kind["memory"], kind["disk"]) == ("cx23", "x86", 2, "shared", 4, 40))
    helsinki, = [loc for loc in kind["locations"] if loc["name"] == "hel1"]
    require(helsinki["available"] is True and helsinki["deprecation"] is None)
    key, = inv["ssh_keys"]
    for item in (key, data["data.hcloud_ssh_key.admin"], data["data.hcloud_ssh_key.pinned"]):
        require(str(item["id"]) == values["key_id"] and item["public_key"] == key["public_key"])
        require(item["fingerprint"] == values["key_fingerprint"])
    match = re.fullmatch(r"(ssh-ed25519 (AAAAC3NzaC1lZDI1NTE5AAAA[I-L][A-Za-z0-9+/]{43}))( [^\r\n]*)?",
                         key["public_key"])
    require(match)
    blob = base64.b64decode(match[2], validate=True)
    require(hashlib.md5(blob, usedforsecurity=False).digest().hex(":") == key["fingerprint"])
    return boot_hash(match[1], values["initial_endpoints"])


def rules(items):
    require(len(items) == 4)
    result = {}
    for rule in items:
        require(rule["direction"] == "out" and rule["source_ips"] in ([], None))
        require(rule.get("description") in ("", None))
        result[rule["protocol"], rule["port"]] = destinations(rule["destination_ips"])
    require(result.keys() == PORTS.keys())
    return result


def unknown(mask):
    if isinstance(mask, dict):
        return any(map(unknown, mask.values()))
    if isinstance(mask, list):
        return any(map(unknown, mask))
    return mask is not False


def indexed(resources):
    return unique([(r["address"], r) for r in resources])


def check_archive(path):
    # Terraform JSON lists references but omits operations on those references.
    root = TEMPLATE.parent
    names = {"main.tf", "variables.tf", "versions.tf", "outputs.tf"}
    require({p.name for p in root.iterdir() if p.name.endswith((".tf", ".tf.json"))} == names)
    expected = {"tfconfig/m-/" + name: (root / name).read_bytes() for name in names}
    expected[".terraform.lock.hcl"] = (root / ".terraform.lock.hcl").read_bytes()
    require(hashlib.sha256(expected["tfconfig/m-/main.tf"]).hexdigest() == MAIN_SHA256)
    with zipfile.ZipFile(path) as saved:
        members = unique([(item.filename, item) for item in saved.infolist()])
        require(members.keys() == expected.keys() | {"tfconfig/modules.json", "tfplan", "tfstate", "tfstate-prev"})
        require(all(item.orig_filename == item.filename and item.compress_type in (0, 8)
                    for item in members.values()))
        require(sum(item.file_size for item in members.values()) <= 64 * 1024 * 1024)
        require(saved.testzip() is None and members["tfplan"].file_size > 0)
        modules = json.loads(saved.read("tfconfig/modules.json"), object_pairs_hook=unique)
        require(modules == [{"Key": "", "Dir": "."}])
        require(all(saved.read(name) == content for name, content in expected.items()))


def show_plan(path):
    # No provider credentials, debug logging, CLI arguments or update checks.
    env = {key: os.environ[key] for key in ("PATH", "HOME", "TMPDIR", "TF_DATA_DIR") if key in os.environ}
    env.update(CHECKPOINT_DISABLE="1", TF_IN_AUTOMATION="1")

    def terraform(*args, timeout):
        result = subprocess.run(["terraform", *args], check=True, timeout=timeout, env=env,
                                stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        return json.loads(result.stdout, object_pairs_hook=unique)

    require(terraform("version", "-json", timeout=5)["terraform_version"] == TERRAFORM_VERSION)
    return terraform(f"-chdir={TEMPLATE.parent}", "show", "-json", str(path), timeout=20)


def check_plan(plan, mode, values):
    fresh(plan["timestamp"])
    require(plan["terraform_version"] == TERRAFORM_VERSION and plan["format_version"] == "1.2")
    require(plan["complete"] is True and plan["errored"] is False and plan["applyable"] is (mode != "steady"))
    require(plan["checks"] and all(c["status"] == "pass" for c in plan["checks"]))
    for field in ("resource_drift", "deferred_changes", "action_invocations"):
        require(plan.get(field, []) == [])
    require(plan["variables"] == {k: {"value": v} for k, v in values.items()})
    config = plan["configuration"]
    require(set(config["provider_config"]) == {"hcloud"})
    provider = config["provider_config"]["hcloud"]
    require(provider["full_name"] == PROVIDER and provider["version_constraint"] == "1.72.0"
            and not provider.get("expressions"))
    configured = indexed(config["root_module"]["resources"])
    for address in (SERVER, FIREWALL):
        require(not configured[address].get("provisioners"))
    server = configured[SERVER]
    require(server["expressions"]["firewall_ids"] == {"references": [FIREWALL + ".id", FIREWALL]})
    prior = plan["prior_state"]["values"]["root_module"]
    planned = plan["planned_values"]["root_module"]
    require(not prior.get("child_modules") and not planned.get("child_modules"))
    state = indexed(prior["resources"])
    data = {k: r["values"] for k, r in state.items() if r["mode"] == "data"}
    require(set(data) == {"data.hcloud_image.release", "data.hcloud_ssh_key.admin", "data.hcloud_ssh_key.pinned"})
    require(set(state) - set(data) == (set() if mode == "create" else {SERVER, FIREWALL}))
    require(all(state[k]["mode"] == "managed" for k in set(state) - set(data)))
    resources = indexed(planned["resources"])
    entries = indexed(plan["resource_changes"])
    require(entries.keys() == resources.keys() == {SERVER, FIREWALL})
    actions = {}
    for address, entry in entries.items():
        require(entry["mode"] == resources[address]["mode"] == "managed" and entry["provider_name"] == PROVIDER)
        require("previous_address" not in entry and "deposed" not in entry)
        change = entry["change"]
        require("importing" not in change and not change.get("replace_paths"))
        require(change["after"] == resources[address]["values"])
        require(change["before"] == (None if mode == "create" else state[address]["values"]))
        if change["actions"] == ["no-op"]:
            require(change["before"] == change["after"])
        else:
            actions[address] = change["actions"]
        mask = change["after_unknown"].copy()
        if mode == "create":
            require(mask.pop("id") is True and "id" not in change["after"])
            if address == SERVER:
                require(mask.pop("firewall_ids") is True and "firewall_ids" not in change["after"])
                for key in ("backup_window", "datacenter", "ipv4_address", "ipv6_address",
                            "ipv6_network", "primary_disk_size", "status"):
                    mask.pop(key, None)
                for net in mask.get("public_net", []):
                    net.pop("ipv4", None)
                    net.pop("ipv6", None)
            else:
                mask.pop("labels", None)
        require(not unknown(mask))
    require(permitted(mode, actions))
    return data, entries[SERVER]["change"]["after"], entries[FIREWALL]["change"]


def check(directory, mode):
    def read(name):
        return json.loads((directory / (name + ".json")).read_text(), object_pairs_hook=unique)

    path = (directory / ("steady.plan" if mode == "steady" else "vault.plan")).resolve(strict=True)
    check_archive(path)
    plan = show_plan(path)
    # Preserve JSON types even where Python considers true and 1 equal.
    require(json.dumps(plan, sort_keys=True, allow_nan=False) ==
            json.dumps(read("plan"), sort_keys=True, allow_nan=False))
    values, inv = read("vault.tfvars"), read("inventory")
    validate_inputs(values)
    data, server, change = check_plan(plan, mode, values)
    digest = evidence(read("manifest"), inv, values, data)
    require(server["user_data"] == digest and server["ssh_keys"] == [values["key_id"]])
    require(server["image"] == values["image_id"] and server["location"] == "hel1" and server["server_type"] == "cx23")
    require(all(server[k] is True for k in ("backups", "delete_protection", "rebuild_protection")))
    require(server["ignore_remote_firewall_ids"] is False and server["network"] == [])
    require(not server.get("rescue") and not server.get("iso"))
    net, = server["public_net"]
    require(net["ipv4_enabled"] is True and net["ipv6_enabled"] is False)
    fw = change["after"]
    require(server["name"] == fw["name"] == "node-01")
    target = rules(fw["rule"])
    require(target == {pair: values["egress"][group] for pair, group in PORTS.items()})
    if mode == "create":
        require(values["initial_endpoints"] == values["egress"] and fw["apply_to"] == [])
        require(inv["servers"] == inv["firewalls"] == [] and inv["release"] is None)
        return
    live, = inv["servers"]
    firewall, = inv["firewalls"]
    record = inv["release"]
    require(record["user_data"] == digest and record["digest"] == inv["approved_digest"])
    require(record["image_id"] == values["image_id"] and record["initial_endpoints"] == values["initial_endpoints"])
    require(record["server_id"] == str(live["id"]) == server["id"])
    require(record["firewall_id"] == str(firewall["id"]) == fw["id"])
    require(all(type(item["id"]) is int and item["id"] > 0 for item in (live, firewall)))
    require(live["location"]["name"] == "hel1" and live["server_type"]["name"] == "cx23")
    require(str(live["image"]["id"]) == values["image_id"] and live["status"] == "running")
    require(live["public_net"]["ipv4"]["blocked"] is False and live["public_net"]["ipv6"] is None)
    require(live["private_net"] == [])
    require(live["name"] == firewall["name"] == "node-01" and live["backup_window"])
    require(live["protection"]["delete"] is True and live["protection"]["rebuild"] is True)
    attachment, = live["public_net"]["firewalls"]
    require(attachment["status"] == "applied" and server["firewall_ids"] == [attachment["id"]] == [firewall["id"]])
    require(fw["apply_to"] == [dict(server=live["id"], label_selector="")])
    applied, = firewall["applied_to"]
    require(applied["type"] == "server" and applied["server"]["id"] == live["id"])
    old = change["before"]
    require(dict(old, rule=fw["rule"]) == fw)
    original = rules(old["rule"])
    require(original == rules(firewall["rules"]) and (original != target) == (mode == "refresh"))


if __name__ == "__main__":
    try:
        _, command, path, mode = sys.argv
        require(command == "check")
        check(Path(path), mode)
    except (OSError, ValueError, TypeError, KeyError, AttributeError, OverflowError,
            RuntimeError, EOFError, subprocess.SubprocessError, zipfile.BadZipFile, zlib.error):
        sys.exit("release rejected")
