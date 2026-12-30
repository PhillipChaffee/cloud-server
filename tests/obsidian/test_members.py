"""Run the account workflow against a stateful, synthetic CouchDB double."""
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location(
    "members", Path(__file__).resolve().parents[2] / "ops/obsidian/db/members.py"
)
members = importlib.util.module_from_spec(spec)
with patch("sys.dont_write_bytecode", True):
    spec.loader.exec_module(members)
security = members.security


class Membership(unittest.TestCase):
    def test_closed_when_empty(self):
        self.assertEqual(security([])["members"], {"names": [], "roles": ["_admin"]})
        self.assertEqual(security(["trial_mac"])["members"]["names"], ["trial_mac"])

    def setUp(self):
        self.users = {}
        self.policy = {}
        self.leak = False
        self.session = None
        self.stale = None
        self.passwords = {"trial_mac": "a" * 32, "trial_ios": "b" * 32}
        self.documents = {}
        self.admin = ("maintenance", "x")
        self.anonymous = False
        self.exists = True
        self.admins = {"maintenance": "x"}
        self.delay_bootstrap = False

    def request(self, method, path, auth=None, body=None):
        if path.startswith("/_users/"):
            name = path.split(":")[-1].split("?")[0]
            if method == "PUT":
                self.users[name] = dict(body, _rev="1-x")
                return 201, {}, None
            if method == "DELETE":
                self.assertEqual(path.split("?")[1], "rev=1-x")
                del self.users[name]
                return 200, {}, None
            return (200, self.users[name], None) if name in self.users else (404, {}, None)
        if path == "/vault_trial/_security":
            if auth != self.admin:
                return 403, {}, None
            if method == "PUT":
                self.policy = body
            return 200, self.policy, None
        if path.startswith("/_node/_local/_config/admins/"):
            self.assertEqual(auth, self.admin)
            name = path.split("/")[-1]
            if method == "PUT":
                self.admins[name] = body
                return 200, "", None
            if method == "DELETE":
                del self.admins[name]
                return 200, "", None
            return (200, "", None) if name in self.admins else (404, {}, None)
        if path == "/_session":
            if isinstance(auth, str):
                name = auth.split("=")[1]
                if name in self.admins or name in self.users or self.stale == "cookie":
                    roles = ["_admin"] if name.endswith("_bootstrap") else []
                    return 200, {"userCtx": {"name": name, "roles": roles}}, None
                return 200, {"userCtx": {"name": None, "roles": []}}, None
            name, password = auth
            if name == "trial_bootstrap" and self.delay_bootstrap:
                self.delay_bootstrap = False
                return 401, {}, None
            if self.admins.get(name) == password:
                roles = ["_admin"]
            elif self.users.get(name, {}).get("password") == password or self.stale == "password":
                roles = []
            else:
                return 401, {}, None
            if method == "POST":
                self.assertEqual(body, {"name": name, "password": password})
                return 200, {"name": name}, "AuthSession=" + name
            return 200, {"userCtx": {"name": name, "roles": roles}}, None
        if path in ("/vault_trial", "/vault_trial/fixture"):
            if path == "/vault_trial" and method == "PUT":
                self.assertFalse(self.exists)
                self.exists = True
                return 201, {}, None
            if not self.exists:
                return 404, {}, None
            if self.anonymous and auth is None:
                return 200, {}, None
            if isinstance(auth, str):
                self.session = auth
                name = auth.split("=")[1]
                if self.leak:
                    return 200, {"db_name": "vault_trial"}, None
            else:
                name = auth[0] if auth else None
            if name in self.admins or name in self.policy.get("members", {}).get("names", []):
                if path.endswith("/fixture") and method == "PUT":
                    self.documents[path] = body
                    return 201, {}, None
                return 200, {"db_name": "vault_trial", "doc_count": len(self.documents),
                             "doc_del_count": 0}, None
            return 401, {}, None
        raise AssertionError(path)

    def run_action(self, action, passwords=None):
        with patch.object(members, "request", self.request):
            members.manage("vault_trial", action, ("maintenance", "x"), passwords or self.passwords)

    def test_recreation(self):
        self.run_action("apply")
        self.policy = {}
        with self.assertRaises(ValueError):
            self.run_action("verify")
        self.run_action("apply")
        self.run_action("verify")

    def test_wrong_database(self):
        with self.assertRaises(ValueError):
            members.manage("vault_main", "apply", ("maintenance", "x"), self.passwords)

    def test_revoke(self):
        self.run_action("apply")
        self.run_action("revoke", {"trial_ios": "b" * 32})
        self.assertEqual(self.session, "AuthSession=trial_ios")
        self.assertEqual(self.policy, security(["trial_mac"]))
        self.assertNotIn("trial_ios", self.users)
        self.run_action("revoke", {"trial_mac": "a" * 32})
        self.assertEqual(self.policy, security([]))

    def test_session_survives(self):
        self.run_action("apply")
        self.leak = True
        with patch.object(members.time, "sleep") as delay, self.assertRaises(ValueError):
            self.run_action("revoke", {"trial_ios": "b" * 32})
        self.assertLessEqual(delay.call_count, 20)

    def test_access_matrix(self):
        self.run_action("apply")
        mac = ("trial_mac", self.passwords["trial_mac"])
        self.users["nonmember"] = {"password": "x"}
        for auth in (None, ("nonmember", "x")):
            self.assertIn(self.request("GET", "/vault_trial", auth)[0], members.DENIED)
            self.assertIn(self.request("PUT", "/vault_trial/fixture", auth, {})[0], members.DENIED)
        self.assertEqual(self.request("PUT", "/vault_trial/fixture", mac, {})[0], 201)
        self.assertEqual(self.request("PUT", "/vault_trial/_security", mac, {})[0], 403)
        self.anonymous = True
        with self.assertRaises(ValueError):
            self.run_action("verify")

    def test_no_replacement_of_existing_users(self):
        self.run_action("apply")
        old = self.users.copy()
        with self.assertRaises(ValueError):
            self.run_action("apply", {"trial_mac": "d" * 32})
        self.assertEqual(old, self.users)
        self.users["trial_ios"]["roles"] = ["operator"]
        with self.assertRaises(ValueError):
            self.run_action("verify")

    def test_wrong_namespace_stops_before_credentials(self):
        with (patch.object(members.sys, "argv", ["members.py", "vault_trial", "apply"]),
              patch.object(members.sys.stdin, "isatty", return_value=True),
              patch.object(members.os, "geteuid", return_value=0),
              patch.object(members.os, "readlink", return_value="host"),
              patch.object(Path, "read_text", return_value="host"),
              patch.object(members, "credentials") as prompt):
            with self.assertRaises(ValueError):
                members.main()
            prompt.assert_not_called()

    def test_no_duplicate_or_blank_credentials(self):
        for passwords in (["a" * 32] * 2, [""]):
            with (patch("builtins.input", return_value="mac ios"),
                  patch.object(members.getpass, "getpass", side_effect=passwords)):
                with self.assertRaises(ValueError):
                    members.credentials("vault_trial", "apply")

    def test_apply_requires_existing_database(self):
        self.exists = False
        with self.assertRaises(ValueError):
            self.run_action("apply")
        self.assertFalse(self.exists)
        self.assertFalse(self.users)

    def test_bootstrap_and_retire(self):
        self.exists = False
        temporary = {"trial_bootstrap": "c" * 32}
        self.delay_bootstrap = True
        with patch.object(members.time, "sleep") as delay:
            self.run_action("bootstrap", temporary)
            delay.assert_called_once_with(0.25)
        self.assertEqual(self.policy, security([]))
        self.assertIn("trial_bootstrap", self.admins)
        self.run_action("apply")
        self.run_action("retire", temporary)
        self.assertEqual(self.session, "AuthSession=trial_bootstrap")
        self.assertEqual(self.admins, {"maintenance": "x"})
        self.run_action("verify")
        with self.assertRaises(ValueError):
            self.run_action("bootstrap", temporary)
        self.assertEqual(self.admins, {"maintenance": "x"})

    def test_session_transport(self):
        with patch.object(members.http.client, "HTTPConnection") as connection:
            client = connection.return_value
            response = client.getresponse.return_value
            response.status = 200
            response.read.return_value = b'{"name":"trial_mac"}'
            response.getheader.return_value = "AuthSession=fake; Path=/; HttpOnly"
            auth = ("trial_mac", self.passwords["trial_mac"])
            body = {"name": auth[0], "password": auth[1]}
            _, _, cookie = members.request("POST", "/_session", auth, body)
            self.assertEqual(cookie, "AuthSession=fake")
            connection.assert_called_once_with("127.0.0.1", 5984, timeout=10)
            method, path, data, headers = client.request.call_args.args
            self.assertEqual((method, path), ("POST", "/_session"))
            self.assertEqual(members.json.loads(data), body)
            self.assertEqual(headers["Content-Type"], "application/json")
            members.request("GET", "/vault_trial", cookie)
            headers = client.request.call_args.args[-1]
            self.assertEqual(headers["Cookie"], cookie)
            self.assertNotIn("Authorization", headers)
            self.assertEqual(client.close.call_count, 2)

    def test_revoke_rejects_still_authenticated_cookie(self):
        self.run_action("apply")
        self.stale = "cookie"
        with patch.object(members.time, "sleep"), self.assertRaises(ValueError):
            self.run_action("revoke", {"trial_ios": "b" * 32})
        self.assertNotIn("trial_ios", self.users)

    def test_retire_rejects_still_authenticated_password(self):
        self.exists = False
        temporary = {"trial_bootstrap": "c" * 32}
        self.run_action("bootstrap", temporary)
        self.stale = "password"
        with patch.object(members.time, "sleep"), self.assertRaises(ValueError):
            self.run_action("retire", temporary)
        self.assertNotIn("trial_bootstrap", self.admins)

    def test_retire_after_failed_recreation(self):
        self.exists = False
        temporary = {"trial_bootstrap": "c" * 32}
        self.run_action("bootstrap", temporary)
        self.exists = False
        self.run_action("retire", temporary)
        self.assertNotIn("trial_bootstrap", self.admins)
        self.assertFalse(self.exists)
