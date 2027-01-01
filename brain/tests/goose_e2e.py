"""Run a disposable Goose 1.51.0 hub with a loopback Agent Gateway fixture."""
import argparse
from contextlib import ExitStack, closing, contextmanager
import hashlib
import hmac
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from itertools import count
import json
import os
from pathlib import Path
import runpy
import secrets
import shutil
import socket
import ssl
import subprocess
import tempfile
from threading import Thread
import time
import unittest

HOST = "127.0.0.1"
MODEL = "zai-org/GLM-5.3-Flash"
CONFIG = Path(__file__).resolve().parents[1] / "ops/goose"
HISTORY = [
    ("user", "Our test project is Maple 47. Reply with its name."),
    ("assistant", "Maple 47"),
    ("user", "What is the test project?"),
    ("assistant", "The project is Maple 47."),
]
CHECK = unittest.TestCase()


class Completion(BaseHTTPRequestHandler):
    timeout = 10

    def do_POST(self):
        auth = self.headers.get_all("Authorization", [])
        if len(auth) != 1 or not hmac.compare_digest(auth[0], f"Bearer {self.server.token}"):
            return self.send_error(401)
        length = int(self.headers.get("Content-Length", 0))
        if self.path != "/v1/chat/completions" or not 0 < length <= 1_000_000:
            return self.send_error(400)
        body = json.loads(self.rfile.read(length))
        if body["model"] != MODEL or body.get("stream") is not True:
            return self.send_error(400)

        messages = [(m["role"], m["content"].partition("\n<turn-context>")[0])
                    for m in body["messages"] if m["role"] != "system"]
        if messages in (HISTORY[:1], HISTORY[:3]):
            self.server.chats.append(len(messages))
            answer = HISTORY[len(messages)][1]
        elif len(messages) == 1 and messages[0][1].endswith("Generate a short title for the above messages."):
            answer = "Fixture title"
        else:
            return self.send_error(400)

        self.send_response(200)
        self.send_header("Content-Type", "text/event-stream")
        self.end_headers()
        for delta, stop in [({"role": "assistant", "content": answer}, None), ({}, "stop")]:
            packet = dict(id=f"chatcmpl-{len(messages)}", object="chat.completion.chunk", created=1,
                          model=MODEL, choices=[dict(index=0, delta=delta, finish_reason=stop)])
            self.wfile.write(f"data: {json.dumps(packet)}\n\n".encode())
        self.wfile.write(b"data: [DONE]\n\n")

    def log_message(self, *args):
        pass


class Gateway(ThreadingHTTPServer):
    allow_reuse_address = False
    allow_reuse_port = False
    peer = None

    def verify_request(self, request, client_address):
        return client_address[0] == self.peer

    def handle_error(self, request, client_address):
        # A malformed request must never put a prompt or credential in a traceback.
        pass


@contextmanager
def gateway(ip, port, token):
    with Gateway((ip, port), Completion) as server:
        server.token = token
        server.chats = []
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield server
        finally:
            server.peer = None
            server.shutdown()
            thread.join()


def configure(home, port):
    config = home / "config"
    (config / "custom_providers").mkdir(parents=True)
    shutil.copyfile(CONFIG / "config.yaml", config / "config.yaml")
    path = Path("custom_providers/together.json")
    settings = json.loads((CONFIG / path).read_text())
    CHECK.assertEqual(settings["api_key_env"], "BRAIN_GATEWAY_TOKEN")
    CHECK.assertEqual(settings["base_url"], "http://@GATEWAY@:3000/v1/chat/completions")
    settings["base_url"] = f"http://{HOST}:{port}/v1/chat/completions"
    (config / path).write_text(json.dumps(settings))


@contextmanager
def hub(home, pairing, token):
    env = dict(PATH=os.environ["PATH"], HOME=str(home), GOOSE_PATH_ROOT=str(home),
               GOOSE_DISABLE_KEYRING="1", GOOSE_TELEMETRY_OFF="1", BRAIN_GATEWAY_TOKEN=token,
               GOOSE_SERVER__SECRET_KEY=pairing, ALL_PROXY=f"http://{HOST}:1", NO_PROXY=HOST)
    with socket.socket() as sock:
        sock.bind((HOST, 0))
        port = sock.getsockname()[1]
    command = ["goose", "serve", "--platform", "desktop", "--host", HOST, "--port", str(port), "--tls"]
    with subprocess.Popen(command, env=env, cwd=home, stdin=subprocess.DEVNULL,
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL) as server:
        try:
            deadline = time.monotonic() + 15
            while server.poll() is None and time.monotonic() < deadline:
                try:
                    with socket.create_connection((HOST, port), timeout=1):
                        break
                except ConnectionRefusedError:
                    time.sleep(0.1)
            else:
                raise RuntimeError(f"Goose did not start (exit code {server.poll()})")
            yield port
        finally:
            server.terminate()
            try:
                server.wait(5)
            except subprocess.TimeoutExpired:
                server.kill()


def fingerprint(cert):
    return hashlib.sha256(cert).digest().hex(":").upper()


@contextmanager
def desktop(host, port, pin, pairing):
    # Goose uses a self-signed leaf. Check every socket before sending the pairing header.
    tls = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    tls.check_hostname = False
    tls.verify_mode = ssl.CERT_NONE
    headers = {"Content-Type": "application/json", "X-Secret-Key": pairing,
               "Accept": "application/json, text/event-stream"}
    with ExitStack() as stack:
        def channel():
            client = stack.enter_context(closing(http.client.HTTPSConnection(host, port, context=tls, timeout=10)))
            client.connect()
            client.auto_open = False
            if fingerprint(client.sock.getpeercert(binary_form=True)) != pin:
                raise ValueError("Goose TLS fingerprint mismatch")
            return client

        client = channel()
        init = dict(jsonrpc="2.0", id=1, method="initialize", params=dict(protocolVersion=1, clientCapabilities={}))
        client.request("POST", "/acp", body=json.dumps(init), headers=headers)
        with client.getresponse() as reply:
            CHECK.assertEqual(reply.status, 200)
            CHECK.assertEqual(json.loads(reply.read())["result"]["agentInfo"]["version"], "1.51.0")
            headers["Acp-Connection-Id"] = reply.headers["Acp-Connection-Id"]

        # ACP acknowledges requests with HTTP 202. Replies arrive on a separate stream per session.
        streams = {}
        ids = count(2)

        def request(method, **params):
            session = params.get("sessionId")
            target = headers | ({"Acp-Session-Id": session} if session else {})
            if session not in streams:
                stream = channel()
                stream.request("GET", "/acp", headers=target)
                streams[session] = stack.enter_context(stream.getresponse())
                CHECK.assertEqual(streams[session].status, 200)

            request_id = next(ids)
            payload = dict(jsonrpc="2.0", id=request_id, method=method, params=params)
            client.request("POST", "/acp", body=json.dumps(payload), headers=target)
            with client.getresponse() as reply:
                CHECK.assertEqual(reply.status, 202)
                reply.read()

            messages = []
            for line in streams[session]:
                if not line.startswith(b"data:"):
                    continue
                event = json.loads(line[5:])
                if event.get("id") == request_id:
                    CHECK.assertNotIn("error", event)
                    return event["result"], messages
                if event.get("method") == "session/update":
                    CHECK.assertEqual(event["params"]["sessionId"], session)
                    update = event["params"]["update"]
                    roles = {"user_message_chunk": "user", "agent_message_chunk": "assistant"}
                    if role := roles.get(update["sessionUpdate"]):
                        messages.append((role, update["content"]["text"]))
            raise AssertionError(f"Goose closed the stream before answering {method}")

        yield request


def turn(request, cwd, session):
    if session is None:
        result, _ = request("session/new", cwd=cwd, mcpServers=[])
        session = result["sessionId"]
        CHECK.assertTrue(session)
        index = 0
    else:
        _, replay = request("session/load", sessionId=session, cwd=cwd, mcpServers=[])
        CHECK.assertEqual(replay, HISTORY[:2])
        index = 2
    result, messages = request("session/prompt", sessionId=session, prompt=[dict(type="text", text=HISTORY[index][1])])
    CHECK.assertEqual(result["stopReason"], "end_turn")
    CHECK.assertEqual(messages, [HISTORY[index + 1]])
    return session


def smoke(runtime, home, provider):
    authenticate = runpy.run_path(str(runtime / "skills/setup-hetzner-brain/scripts/goose_server.py"))["authenticate"]
    provider.peer = HOST
    configure(home, provider.server_port)
    cert = home / "config/tls/server.pem"
    pairing = secrets.token_hex(32)
    session = None
    for start in range(3):
        with hub(home, pairing, provider.token) as port:
            if start == 0:
                pin = fingerprint(ssl.PEM_cert_to_DER_cert(cert.read_text()))
                with CHECK.assertRaisesRegex(SystemExit, "fingerprint mismatch"):
                    authenticate(HOST, ":".join(["00"] * 32), pairing, port)
                with CHECK.assertRaisesRegex(SystemExit, "refused ACP"):
                    authenticate(HOST, pin, "0" * 64, port)
            authenticate(HOST, pin, pairing, port)
            with desktop(HOST, port, pin, pairing) as request:
                if start < 2:
                    session = turn(request, str(home), session)
                else:
                    _, replay = request("session/load", sessionId=session, cwd=str(home), mcpServers=[])
                    CHECK.assertEqual(replay, HISTORY)
    CHECK.assertEqual(provider.chats, [1, 3])
    print(f"PASS Goose 1.51.0 TLS and ACP, wrong pin and key rejected, session {session} replayed "
          "both turns once after two restarts. The gateway fixture received the full conversation.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runtime", type=Path, help="Path to the pinned personal-ai-setup checkout")
    runtime = parser.parse_args().runtime
    with tempfile.TemporaryDirectory() as directory, gateway(HOST, 0, "bg_" + secrets.token_hex(32)) as provider:
        smoke(runtime, Path(directory), provider)
