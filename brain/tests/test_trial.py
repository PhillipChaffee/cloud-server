from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import trial
import gateway


class Trial(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.local = Path(temp.name).resolve()

    def test_selects_only_the_named_context(self):
        config = self.local / "cli.toml"
        config.write_text('active_context="other"\n[[contexts]]\nname="other"\ntoken="' + "0" * 64 + '"\n')
        config.chmod(0o600)
        with self.assertRaises(trial.Refused):
            trial.trial_token(config)
        config.write_text(config.read_text() + '[[contexts]]\nname="brain-test"\ntoken="' + "1" * 64 + '"\n')
        self.assertEqual(trial.trial_token(config), "1" * 64)
        config.chmod(0o644)
        with self.assertRaises(trial.Refused):
            trial.trial_token(config)

    def test_refuses_public_or_ambiguous_destinations(self):
        for ip in (None, "192.0.2.2", "::1", "100.100.100.100", "100.80.90.1:443", "100.80.90.1\naccept"):
            with self.subTest(ip=ip), self.assertRaises(SystemExit):
                gateway.address(ip)

    def test_retire_after_cloud_delete_before_state_write(self):
        run = self.local / "runs/run-test"
        run.mkdir(mode=0o700, parents=True)
        (self.local / "active.json").write_text(json.dumps({"run": str(run)}))
        trial_id = "trial-123456789abc"
        ledger = dict(run_id=trial_id, project="brain-test", initial_inventory={"server": []},
                      write_pending="destroy", live_ids={})
        journal = run / "ledger.json"
        journal.write_text(json.dumps(ledger))
        commands = []

        def server(action, *flags, **env):
            commands.append((action, *flags))
            if action == "destroy" and not flags:
                ledger["review"] = dict(action="destroy", code="retry")
            elif action == "destroy" and flags == ("--approve", "retry"):
                ledger["write_pending"] = None
            journal.write_text(json.dumps(ledger))

        with (patch.dict(os.environ, BRAIN_TRIAL=trial_id), patch.object(trial, "command", server),
              patch.object(trial, "capture", return_value='{"servers":[]}'), redirect_stdout(io.StringIO())):
            trial.retire(trial.trial_run(self.local), "fixture")
        self.assertEqual(commands, [("reconcile",), ("destroy",), ("destroy", "--approve", "retry"),
                                    ("reconcile",)])
