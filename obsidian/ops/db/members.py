#!/usr/bin/python3 -I
"""Maintain named device accounts on the guest's isolated CouchDB loopback."""
import base64
import fcntl
import getpass
import http.client
import json
import os
from pathlib import Path
import re
import socket
import sys
import time
import warnings

DATABASES = {"vault_trial": "trial_", "vault_main": "main_"}
DEVICES = ("mac", "ios", "android")
ACTIONS = ("apply", "verify", "revoke", "bootstrap", "retire")
DENIED = (401, 403)
CONFIG = "/_node/_local/_config/admins/"


def require(condition):
    if not condition:
        raise ValueError("membership check failed")


def security(names: list[str]) -> dict:
    return {"admins": {"names": [], "roles": []},
            "members": {"names": names, "roles": [] if names else ["_admin"]}}


def request(method, path, auth=None, body=None):
    headers = {"Accept": "application/json"}
    if isinstance(auth, str):
        headers["Cookie"] = auth
    elif auth:
        encoded = base64.b64encode(":".join(auth).encode()).decode()
        headers["Authorization"] = "Basic " + encoded
    if body is not None:
        headers["Content-Type"] = "application/json"
        body = json.dumps(body).encode()
    connection = http.client.HTTPConnection("127.0.0.1", 5984, timeout=10)
    try:
        connection.request(method, path, body, headers)
        response = connection.getresponse()
        cookie = response.getheader("Set-Cookie", "").split(";")[0]
        return response.status, json.loads(response.read()), cookie
    finally:
        connection.close()


def identity(auth, admin=False, creating=False, expected=None):
    for _ in range(20 if creating else 1):
        status, data, _ = request("GET", "/_session", auth)
        if status != 401 or not creating:
            break
        time.sleep(0.25)
    require(status == 200 and data["userCtx"]["name"] == (expected or auth[0]))
    roles = data["userCtx"]["roles"]
    require("_admin" in roles if admin else roles == [])


def confirm_access(path, auth):
    status, data, _ = request("GET", path, auth)
    require(status == 200 and data["db_name"] == path[1:])


def reconcile(path, maintenance, names, write=True):
    endpoint = path + "/_security"
    expected = security(names)
    if write:
        require(request("PUT", endpoint, maintenance, expected)[0] in (200, 201))
    status, actual, _ = request("GET", endpoint, maintenance)
    require(status == 200 and actual == expected)
    require(request("GET", path)[0] in DENIED)


def user_path(name):
    return "/_users/org.couchdb.user:" + name


def account(name, maintenance):
    status, doc, _ = request("GET", user_path(name), maintenance)
    if status == 404:
        return None
    require(status == 200 and doc["name"] == name and doc["type"] == "user"
            and doc["roles"] == [] and re.fullmatch(r"[0-9]+-[a-zA-Z0-9]+", doc["_rev"]))
    return doc["_rev"]


def prior_session(path, auth, admin=False):
    identity(auth, admin)
    status, data, cookie = request("POST", "/_session", auth,
                                   {"name": auth[0], "password": auth[1]})
    require(status == 200 and data["name"] == auth[0])
    require(cookie and cookie.startswith("AuthSession=") and cookie != "AuthSession=")
    identity(cookie, admin, expected=auth[0])
    if not admin:
        confirm_access(path, cookie)
    return cookie


def prove_denied(path, auth, cookie):
    for credential in (auth, cookie):
        for _ in range(20):
            status, data, _ = request("GET", "/_session", credential)
            require(status in DENIED or status == 200)
            if status in DENIED or (data["userCtx"]["name"] is None
                                    and data["userCtx"]["roles"] == []):
                if path is None:
                    break
                access = request("GET", path, credential)[0]
                if access in DENIED:
                    break
                require(access == 200)
            time.sleep(0.25)
        else:
            raise ValueError("revocation incomplete")


def revoke(path, maintenance, allowed, auth):
    status, actual, _ = request("GET", path + "/_security", maintenance)
    require(status == 200)
    names = actual["members"]["names"]
    name = auth[0]
    require(names == [n for n in allowed if n in names] and name in names
            and actual == security(names))
    revision = account(name, maintenance)
    require(revision)
    cookie = prior_session(path, auth)
    reconcile(path, maintenance, [n for n in names if n != name])
    require(request("DELETE", user_path(name) + "?rev=" + revision, maintenance)[0] == 200)
    require(account(name, maintenance) is None)
    prove_denied(path, auth, cookie)


def temporary_admin(path, action, maintenance, auth):
    endpoint = CONFIG + auth[0]
    require(account(auth[0], maintenance) is None)
    if action == "bootstrap":
        require(request("GET", endpoint, maintenance)[0] == 404)
        require(request("GET", path, maintenance)[0] == 404)
        require(request("PUT", path, maintenance)[0] == 201)
        reconcile(path, maintenance, [])
        status, info, _ = request("GET", path, maintenance)
        require(status == 200 and info["db_name"] == path[1:]
                and info["doc_count"] == info["doc_del_count"] == 0)
        require(request("PUT", endpoint, maintenance, auth[1])[0] == 200)
        identity(auth, admin=True, creating=True)
    else:
        cookie = prior_session(path, auth, admin=True)
        require(request("DELETE", endpoint, maintenance)[0] == 200)
        require(request("GET", endpoint, maintenance)[0] == 404)
        status = request("GET", path, maintenance)[0]
        require(status in (200, 404))
        prove_denied(path if status == 200 else None, auth, cookie)


def manage(database, action, maintenance, passwords):
    require(database in DATABASES and action in ACTIONS)
    prefix = DATABASES[database]
    path = "/" + database
    allowed = [prefix + device for device in DEVICES]
    names = list(passwords)
    if action in ("bootstrap", "retire"):
        require(names == [prefix + "bootstrap"])
        identity(maintenance, admin=True)
        temporary_admin(path, action, maintenance, next(iter(passwords.items())))
        return

    require(names and names == [n for n in allowed if n in names])
    identity(maintenance, admin=True)
    confirm_access(path, maintenance)
    if action == "revoke":
        require(len(names) == 1)
        revoke(path, maintenance, allowed, next(iter(passwords.items())))
        return

    for name, password in passwords.items():
        require(request("GET", CONFIG + name, maintenance)[0] == 404)
        if account(name, maintenance) is None:
            require(action == "apply")
            body = dict(name=name, type="user", password=password, roles=[])
            require(request("PUT", user_path(name), maintenance, body)[0] == 201)
            require(account(name, maintenance))
        identity((name, password))
    reconcile(path, maintenance, names, write=action == "apply")
    for auth in passwords.items():
        confirm_access(path, auth)


def credentials(database, action):
    if action in ("bootstrap", "retire"):
        selected = ["bootstrap"]
    else:
        prompt = "Device: " if action == "revoke" else "Devices (space-separated): "
        selected = input(prompt).split()
        require(selected and set(selected) <= set(DEVICES)
                and len(set(selected)) == len(selected))
        require(action != "revoke" or len(selected) == 1)
        selected = [device for device in DEVICES if device in selected]
    passwords = {}
    for device in selected:
        name = DATABASES[database] + device
        password = getpass.getpass(name + " password: ")
        require(re.fullmatch(r"[A-Za-z0-9_-]{24,128}", password)
                and password not in passwords.values())
        passwords[name] = password
    return passwords


def main():
    _, database, action = sys.argv
    require(database in DATABASES and action in ACTIONS)
    require(os.geteuid() == 0 and sys.stdin.isatty())
    own = os.readlink("/proc/self/ns/net")
    host = Path("/run/vault-host-net").read_text()
    require(host and own != host and own == Path("/run/couchdb/network").read_text()
            and [name for _, name in socket.if_nameindex()] == ["lo"])
    warnings.simplefilter("error", getpass.GetPassWarning)
    with Path("/etc/vault/db/maintenance").open() as stream:
        fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
        maintenance = ("maintenance", stream.read().strip())
        require(re.fullmatch(r"[a-f0-9]{64}", maintenance[1]))
        manage(database, action, maintenance, credentials(database, action))
    print("Membership checks passed.")


if __name__ == "__main__":
    try:
        main()
    except (Exception, KeyboardInterrupt):
        sys.exit("Membership operation incomplete. Keep access restricted and inspect locally.")
