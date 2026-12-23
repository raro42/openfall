import json
import os
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.request import Request, urlopen

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import openfall_gateway as gw  # noqa: E402


class CaptureHandler(BaseHTTPRequestHandler):
    hits = []

    def log_message(self, fmt, *args):
        return

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or "0")
        body = self.rfile.read(length)
        CaptureHandler.hits.append({"path": self.path, "body": body.decode("utf-8")})
        raw = b'{"ok":true}'
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


class GatewayTest(unittest.TestCase):
    def setUp(self):
        CaptureHandler.hits = []
        self.hook = ThreadingHTTPServer(("127.0.0.1", 0), CaptureHandler)
        self.hook_thread = threading.Thread(target=self.hook.serve_forever, daemon=True)
        self.hook_thread.start()
        hook_port = self.hook.server_address[1]
        self.cfg = {
            "bind": "127.0.0.1",
            "port": 0,
            "token": "test-token",
            "channels": {
                "log": {"enabled": True},
                "telegram": {"enabled": False},
                "signal": {
                    "enabled": True,
                    "rest_url": f"http://127.0.0.1:{hook_port}",
                    "from_number": "+1000",
                    "recipients": ["+2000"],
                },
                "whatsapp": {
                    "enabled": True,
                    "webhook_url": f"http://127.0.0.1:{hook_port}/wa",
                },
                "mail": {"enabled": False},
                "sip": {
                    "enabled": True,
                    "webhook_url": f"http://127.0.0.1:{hook_port}/sip",
                },
            },
        }
        gw.DATA_DIR = tempfile.mkdtemp()
        self.httpd = gw.serve(self.cfg)
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.httpd.server_address[1]}"

    def tearDown(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        self.hook.shutdown()
        self.hook.server_close()

    def test_health(self):
        with urlopen(self.base + "/health") as resp:
            data = json.loads(resp.read().decode("utf-8"))
        self.assertTrue(data["ok"])

    def test_alert_requires_token(self):
        req = Request(
            self.base + "/v1/alert",
            data=b'{"event":"fall"}',
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with self.assertRaises(Exception):
            urlopen(req)

    def test_alert_fans_out(self):
        payload = json.dumps(
            {"event": "fall", "device_id": "watch-1", "peak_g": 3.2, "transport": "wifi"}
        ).encode("utf-8")
        req = Request(
            self.base + "/v1/alert",
            data=payload,
            headers={
                "Content-Type": "application/json",
                "Authorization": "Bearer test-token",
            },
            method="POST",
        )
        with urlopen(req) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        self.assertTrue(data["ok"])
        self.assertTrue(data["channels"]["log"]["ok"])
        self.assertTrue(data["channels"]["signal"]["ok"])
        self.assertTrue(data["channels"]["whatsapp"]["ok"])
        self.assertTrue(data["channels"]["sip"]["ok"])
        self.assertGreaterEqual(len(CaptureHandler.hits), 3)


if __name__ == "__main__":
    unittest.main()
