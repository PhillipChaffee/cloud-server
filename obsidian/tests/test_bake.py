import base64
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile
import unittest
from unittest.mock import patch

from obsidian.tools.bake import matches, prepare, wait, ROOT


class Receipt(unittest.TestCase):
    def setUp(self):
        # No malformed receipt or failed assertion should reach the operator's CLI.
        offline = patch("subprocess.check_output", side_effect=AssertionError("unexpected CLI call"))
        offline.start()
        self.addCleanup(offline.stop)
        scratch = tempfile.TemporaryDirectory()
        self.addCleanup(scratch.cleanup)
        self.root = Path(scratch.name).resolve()
        self.run_dir = self.root / "run"
        self.run_dir.mkdir(mode=0o700)
        for group in ["ops", "image"]:
            shutil.copytree(ROOT / group, self.root / group)
        self.member = self.root / "ops/db/members.py"
        if not self.member.exists():
            self.member.write_text("# synthetic member fixture")
        config = dict(base_image_id="81", build_firewall_id="49", revision="f" * 12)
        (self.run_dir / "build.json").write_text(json.dumps(config))
        self.receipt = self.run_dir / "receipt"

    def prepared(self):
        prepare(self.run_dir, self.root)
        variables = {}
        for line in (self.run_dir / "build.pkrvars.hcl").read_text().splitlines():
            key, value = line.split(" = ")
            variables[key] = json.loads(value)
        return f"PASS {variables['run_id']} 52 {variables['digest']}\n"

    def test_invalid_revision(self):
        path = self.run_dir / "build.json"
        config = json.loads(path.read_text())
        for revision in ("a" * 11, "a" * 13, "A" * 12):
            with self.subTest(revision=revision), self.assertRaisesRegex(ValueError, "invalid revision"):
                run = self.root / revision
                run.mkdir(mode=0o700)
                (run / "build.json").write_text(json.dumps(dict(config, revision=revision)))
                prepare(run, self.root)

    def test_stale_build(self):
        digest = "a" * 64
        self.assertFalse(matches(f"PASS old 52 {digest}", "new", "52", digest))
        self.assertFalse(matches(f"PASS new 51 {digest}", "new", "52", digest))
        self.assertTrue(matches(f"PASS new 52 {digest}", "new", "52", digest))

    def test_receipt(self):
        line = self.prepared()
        with patch("time.sleep", side_effect=lambda delay: self.receipt.write_text(line)) as sleep, \
                patch("obsidian.tools.bake.stop_builder") as stop:
            wait(self.run_dir, "52")
            sleep.assert_called_once_with(5)
            stop.assert_called_once()
        with self.assertRaises((ValueError, FileExistsError)):
            wait(self.run_dir, "52")

    def test_shutdown(self):
        self.receipt.write_text(self.prepared())
        run = self.receipt.read_text().split()[1]
        builder = dict(id=52, name=f"build-{run}", status="running",
                       labels=dict(owner="obsidian", revision="f" * 12, run_id=run))
        for mismatch in (dict(id=53), dict(labels={}), dict(name="other"), dict(status="off")):
            with patch("subprocess.check_output", return_value=json.dumps(builder | mismatch)) as call, \
                    self.assertRaises(ValueError):
                wait(self.run_dir, "52")
            self.assertEqual(call.call_count, 1)
        for failure in (subprocess.TimeoutExpired("hcloud", 25), subprocess.CalledProcessError(1, "hcloud"),
                        b"shutdown accepted"):
            with patch("subprocess.check_output", side_effect=[json.dumps(builder), failure, json.dumps(builder)]), \
                    self.assertRaises((ValueError, subprocess.SubprocessError)):
                wait(self.run_dir, "52")
            self.assertFalse((self.run_dir / "receipt.accepted").exists())
        with patch("subprocess.check_output", side_effect=[
            json.dumps(builder), b"", json.dumps(builder | dict(status="off"))
        ]) as call:
            wait(self.run_dir, "52")
        shutdown = call.call_args_list[1]
        self.assertEqual(shutdown.args[0], ["hcloud", "server", "shutdown", "--wait", "--wait-timeout", "20s", "52"])
        self.assertEqual(shutdown.kwargs["timeout"], 25)
        self.assertTrue((self.run_dir / "receipt.accepted").exists())

    def test_invalid(self):
        line = self.prepared()
        for data in ("", line * 2, line + "\n", line.replace(" 52 ", " 53 "), line[:-2]+"ZZ"):
            self.receipt.write_text(data)
            with self.assertRaises(ValueError):
                wait(self.run_dir, "52")
        self.receipt.write_text(line)
        os.utime(self.receipt, (1, 1))
        with self.assertRaises(ValueError):
            wait(self.run_dir, "52")

    def test_symlink(self):
        tmp = self.root / "link"
        tmp.write_text(self.prepared())
        self.receipt.symlink_to(tmp)
        with self.assertRaises((ValueError, OSError)):
            wait(self.run_dir, "52")

    def test_late(self):
        line = self.prepared()
        with patch("time.monotonic", side_effect=[0, 0, 1201, 1201]), patch(
            "time.sleep", side_effect=lambda delay: self.receipt.write_text(line)
        ), self.assertRaises(TimeoutError):
            wait(self.run_dir, "52")

    def test_reuse(self):
        (self.run_dir / "manifest.json").touch()
        with self.assertRaises(ValueError):
            self.prepared()

    def test_unlisted(self):
        (self.member.parent / "credential").touch()
        with self.assertRaises(ValueError):
            self.prepared()

    def test_linked_asset(self):
        self.member.unlink()
        self.member.symlink_to(self.run_dir / "build.json")
        with self.assertRaises(ValueError):
            self.prepared()

    def test_missing(self):
        self.member.unlink()
        with self.assertRaises(ValueError):
            self.prepared()

    def test_oversize(self):
        self.member.write_bytes(os.urandom(32768))
        with self.assertRaises(ValueError):
            self.prepared()

    def test_bundle(self):
        line = self.prepared()
        data = (self.run_dir / "user-data").read_bytes()
        self.assertLessEqual(len(data), 32768)
        self.assertIn(b"allow_public_ssh_keys: false", data)
        self.assertIn(b"ssh_keys: {}", data)
        self.assertIn(b"After=cloud-final.service", data)
        self.assertLess(data.index(b"sha256sum --check"), data.index(b"tar -xJf"))
        self.assertIn(b"stage 81", data)
        self.assertIn(f'seal {line.split()[1]} "$server" {line.split()[3]}'.encode(), data)
        blob = base64.b64decode(data.split(b"content: ")[1].splitlines()[0], validate=True)
        self.assertEqual(hashlib.sha256(blob).hexdigest(), line.split()[3])
        with tarfile.open(fileobj=io.BytesIO(blob), mode="r:xz") as archive:
            self.assertIn("ops/obsidian/db/members.py", archive.getnames())
            for name in ("stage", "seal", "packages.lock.json"):
                self.assertIn(f"image/obsidian/{name}", archive.getnames())
            self.assertEqual(len(archive.getnames()), 16)
            for member in archive:
                kind, service, *parts = Path(member.name).parts
                self.assertEqual(service, "obsidian")
                self.assertEqual(archive.extractfile(member).read(), self.root.joinpath(kind, *parts).read_bytes())
        self.run_dir.rename(self.root / "old")
        self.run_dir.mkdir(mode=0o700)
        shutil.copy(self.root / "old/build.json", self.run_dir)
        self.member.touch()
        other = self.prepared()
        self.assertNotEqual(line.split()[1], other.split()[1])
        self.assertEqual(line.split()[3], other.split()[3])
