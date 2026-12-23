#!/usr/bin/env python3
"""OpenFall gateway.

The watch posts a fall alert over WiFi. The gateway fans the alert out to
Telegram, Signal, WhatsApp, mail, and SIP. Channels that have no config
stay in dry-run and write a log line.

Python 3.9 standard library only.
"""

from __future__ import annotations

import json
import os
import smtplib
import socket
import ssl
import threading
import time
import uuid
from email.message import EmailMessage
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Tuple
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parent
DEFAULT_CONFIG = ROOT / "config.example.json"
DATA_DIR = ROOT / "data"
MAX_BODY = 16 * 1024


def load_config(path: Optional[Path] = None) -> Dict[str, Any]:
    cfg_path = Path(os.environ.get("OPENFALL_CONFIG", path or DEFAULT_CONFIG))
    with cfg_path.open("r", encoding="utf-8") as fh:
        cfg = json.load(fh)
    token = os.environ.get("OPENFALL_TOKEN")
    if token:
        cfg["token"] = token
    cfg.setdefault("bind", "0.0.0.0")
    cfg.setdefault("port", 8787)
    cfg.setdefault("token", "change-me")
    cfg.setdefault("channels", {})
    return cfg


def http_json(url: str, payload: Dict[str, Any], headers: Optional[Dict[str, str]] = None, timeout: float = 12.0) -> Tuple[int, str]:
    body = json.dumps(payload).encode("utf-8")
    req_headers = {"Content-Type": "application/json"}
    if headers:
        req_headers.update(headers)
    req = Request(url, data=body, headers=req_headers, method="POST")
    try:
        with urlopen(req, timeout=timeout) as resp:
            return resp.getcode(), resp.read().decode("utf-8", "replace")
    except HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", "replace")
    except URLError as exc:
        return 0, str(exc.reason)


def format_alert(alert: Dict[str, Any]) -> str:
    kind = alert.get("event", "fall")
    device = alert.get("device_id", "unknown")
    peak = alert.get("peak_g")
    wifi = alert.get("transport", "wifi")
    peak_txt = f"{peak:.2f} g" if isinstance(peak, (int, float)) else "n/a"
    return (
        f"OpenFall {kind}: device {device}, peak {peak_txt}, "
        f"link {wifi}, time {alert.get('ts', '')}"
    )


def data_dir() -> Path:
    return Path(DATA_DIR)


def send_log(cfg: Dict[str, Any], alert: Dict[str, Any], text: str) -> Dict[str, Any]:
    folder = data_dir()
    folder.mkdir(parents=True, exist_ok=True)
    line = json.dumps({"ts": time.time(), "alert": alert, "text": text}, ensure_ascii=True)
    with (folder / "alerts.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(line + "\n")
    return {"ok": True, "detail": "logged"}


def send_telegram(cfg: Dict[str, Any], alert: Dict[str, Any], text: str) -> Dict[str, Any]:
    ch = cfg.get("channels", {}).get("telegram", {})
    token = ch.get("bot_token") or os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = ch.get("chat_id") or os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        return {"ok": False, "detail": "telegram not configured", "dry_run": True}
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    code, body = http_json(url, {"chat_id": chat_id, "text": text})
    return {"ok": 200 <= code < 300, "detail": body, "status": code}


def send_signal(cfg: Dict[str, Any], alert: Dict[str, Any], text: str) -> Dict[str, Any]:
    ch = cfg.get("channels", {}).get("signal", {})
    rest = ch.get("rest_url") or os.environ.get("SIGNAL_REST_URL")
    number = ch.get("from_number")
    recipients = ch.get("recipients") or []
    if not rest or not number or not recipients:
        return {"ok": False, "detail": "signal not configured", "dry_run": True}
    url = rest.rstrip("/") + "/v2/send"
    code, body = http_json(url, {"number": number, "recipients": recipients, "message": text})
    return {"ok": 200 <= code < 300, "detail": body, "status": code}


def send_whatsapp(cfg: Dict[str, Any], alert: Dict[str, Any], text: str) -> Dict[str, Any]:
    ch = cfg.get("channels", {}).get("whatsapp", {})
    token = ch.get("token") or os.environ.get("WHATSAPP_TOKEN")
    phone_id = ch.get("phone_number_id")
    to = ch.get("to")
    webhook = ch.get("webhook_url")
    if webhook:
        code, body = http_json(webhook, {"text": text, "alert": alert})
        return {"ok": 200 <= code < 300, "detail": body, "status": code}
    if not token or not phone_id or not to:
        return {"ok": False, "detail": "whatsapp not configured", "dry_run": True}
    url = f"https://graph.facebook.com/v21.0/{phone_id}/messages"
    payload = {
        "messaging_product": "whatsapp",
        "to": to,
        "type": "text",
        "text": {"body": text},
    }
    code, body = http_json(url, payload, headers={"Authorization": f"Bearer {token}"})
    return {"ok": 200 <= code < 300, "detail": body, "status": code}


def send_mail(cfg: Dict[str, Any], alert: Dict[str, Any], text: str) -> Dict[str, Any]:
    ch = cfg.get("channels", {}).get("mail", {})
    host = ch.get("smtp_host") or os.environ.get("SMTP_HOST")
    to_addr = ch.get("to")
    from_addr = ch.get("from") or to_addr
    if not host or not to_addr or not from_addr:
        return {"ok": False, "detail": "mail not configured", "dry_run": True}
    port = int(ch.get("smtp_port") or 587)
    msg = EmailMessage()
    msg["Subject"] = "OpenFall alert"
    msg["From"] = from_addr
    msg["To"] = to_addr
    msg.set_content(text)
    try:
        if ch.get("ssl"):
            context = ssl.create_default_context()
            with smtplib.SMTP_SSL(host, port, timeout=12, context=context) as smtp:
                if ch.get("user"):
                    smtp.login(ch["user"], ch.get("password") or "")
                smtp.send_message(msg)
        else:
            with smtplib.SMTP(host, port, timeout=12) as smtp:
                if ch.get("starttls", True):
                    smtp.starttls(context=ssl.create_default_context())
                if ch.get("user"):
                    smtp.login(ch["user"], ch.get("password") or "")
                smtp.send_message(msg)
        return {"ok": True, "detail": "sent"}
    except OSError as exc:
        return {"ok": False, "detail": str(exc)}


def send_sip(cfg: Dict[str, Any], alert: Dict[str, Any], text: str) -> Dict[str, Any]:
    ch = cfg.get("channels", {}).get("sip", {})
    webhook = ch.get("webhook_url")
    if webhook:
        code, body = http_json(webhook, {"text": text, "alert": alert})
        return {"ok": 200 <= code < 300, "detail": body, "status": code}
    host = ch.get("host") or os.environ.get("SIP_HOST")
    user = ch.get("user")
    if not host or not user:
        return {"ok": False, "detail": "sip not configured", "dry_run": True}
    port = int(ch.get("port") or 5060)
    local_ip = ch.get("local_ip") or _local_ip_towards(host)
    call_id = str(uuid.uuid4())
    branch = "z9hG4bK" + uuid.uuid4().hex[:12]
    tag = uuid.uuid4().hex[:8]
    sdp = (
        "v=0\r\n"
        f"o=openfall 0 0 IN IP4 {local_ip}\r\n"
        "s=OpenFall\r\n"
        f"c=IN IP4 {local_ip}\r\n"
        "t=0 0\r\n"
        "m=audio 4000 RTP/AVP 0\r\n"
        "a=rtpmap:0 PCMU/8000\r\n"
    )
    invite = (
        f"INVITE sip:{user}@{host} SIP/2.0\r\n"
        f"Via: SIP/2.0/UDP {local_ip}:5062;branch={branch}\r\n"
        f"From: <sip:openfall@{local_ip}>;tag={tag}\r\n"
        f"To: <sip:{user}@{host}>\r\n"
        f"Call-ID: {call_id}\r\n"
        "CSeq: 1 INVITE\r\n"
        f"Contact: <sip:openfall@{local_ip}:5062>\r\n"
        "Max-Forwards: 70\r\n"
        "User-Agent: OpenFall/0.1\r\n"
        "Content-Type: application/sdp\r\n"
        f"Content-Length: {len(sdp)}\r\n"
        "\r\n"
        f"{sdp}"
    )
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(4.0)
    try:
        sock.sendto(invite.encode("utf-8"), (host, port))
        data, _addr = sock.recvfrom(4096)
        reply = data.decode("utf-8", "replace")
        first = reply.split("\r\n", 1)[0]
        ok = first.startswith("SIP/2.0 1") or first.startswith("SIP/2.0 2")
        return {"ok": ok, "detail": first}
    except OSError as exc:
        return {"ok": False, "detail": str(exc)}
    finally:
        sock.close()


def _local_ip_towards(host: str) -> str:
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect((host, 5060))
        return sock.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        sock.close()


SENDERS: List[Tuple[str, Callable[[Dict[str, Any], Dict[str, Any], str], Dict[str, Any]]]] = [
    ("log", send_log),
    ("telegram", send_telegram),
    ("signal", send_signal),
    ("whatsapp", send_whatsapp),
    ("mail", send_mail),
    ("sip", send_sip),
]


def dispatch(cfg: Dict[str, Any], alert: Dict[str, Any]) -> Dict[str, Any]:
    text = format_alert(alert)
    results = {}
    enabled = cfg.get("channels", {})
    for name, sender in SENDERS:
        ch = enabled.get(name, {"enabled": name == "log"})
        if name != "log" and not ch.get("enabled", False):
            results[name] = {"ok": False, "detail": "disabled", "dry_run": True}
            continue
        if name == "log" and ch.get("enabled", True) is False:
            results[name] = {"ok": False, "detail": "disabled"}
            continue
        results[name] = sender(cfg, alert, text)
    return {"text": text, "channels": results}


class Handler(BaseHTTPRequestHandler):
    cfg: Dict[str, Any] = {}

    def log_message(self, fmt: str, *args: Any) -> None:
        print("%s - %s" % (self.address_string(), fmt % args))

    def _send(self, code: int, payload: Dict[str, Any]) -> None:
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _html(self, code: int, html: str) -> None:
        raw = html.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self) -> None:  # noqa: N802
        if self.path in ("/", "/index.html"):
            self._html(
                200,
                "<!doctype html><html><head><meta charset='utf-8'><title>OpenFall</title></head>"
                "<body><h1>OpenFall gateway</h1>"
                "<p>POST /v1/alert with a bearer token.</p>"
                "<p>GET /health for a live check.</p></body></html>",
            )
            return
        if self.path == "/health":
            self._send(200, {"ok": True, "service": "openfall-gateway"})
            return
        self._send(404, {"ok": False, "error": "not found"})

    def do_POST(self) -> None:  # noqa: N802
        if self.path != "/v1/alert":
            self._send(404, {"ok": False, "error": "not found"})
            return
        auth = self.headers.get("Authorization", "")
        token = self.cfg.get("token") or ""
        if auth != f"Bearer {token}":
            self._send(401, {"ok": False, "error": "unauthorized"})
            return
        length = int(self.headers.get("Content-Length") or "0")
        if length <= 0 or length > MAX_BODY:
            self._send(400, {"ok": False, "error": "bad body"})
            return
        raw = self.rfile.read(length)
        try:
            alert = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._send(400, {"ok": False, "error": "invalid json"})
            return
        if not isinstance(alert, dict):
            self._send(400, {"ok": False, "error": "json object required"})
            return
        alert.setdefault("event", "fall")
        alert.setdefault("ts", time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()))
        result = dispatch(self.cfg, alert)
        self._send(200, {"ok": True, **result})


def serve(cfg: Optional[Dict[str, Any]] = None) -> ThreadingHTTPServer:
    cfg = cfg or load_config()
    Handler.cfg = cfg
    httpd = ThreadingHTTPServer((cfg.get("bind", "0.0.0.0"), int(cfg.get("port", 8787))), Handler)
    return httpd


def main() -> None:
    cfg = load_config()
    httpd = serve(cfg)
    host, port = httpd.server_address[:2]
    print(f"OpenFall gateway on http://{host}:{port}")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("stop")
        httpd.shutdown()


if __name__ == "__main__":
    main()
