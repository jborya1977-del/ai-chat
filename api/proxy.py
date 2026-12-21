from http.server import BaseHTTPRequestHandler
import json
import urllib.request
import urllib.error
import urllib.parse
import ipaddress
import socket


def is_safe_url(url: str) -> bool:
    try:
        p = urllib.parse.urlparse(url)
        if p.scheme != "https" or not p.hostname:
            return False
        host = p.hostname.lower()
        if host in ("localhost", "0.0.0.0") or host.endswith(".local") or host.endswith(".internal"):
            return False
        try:
            ip = ipaddress.ip_address(host)
            if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
                return False
        except ValueError:
            infos = socket.getaddrinfo(host, None)
            for info in infos:
                ip = ipaddress.ip_address(info[4][0])
                if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_reserved:
                    return False
        return True
    except Exception:
        return False


class handler(BaseHTTPRequestHandler):
    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def _json_err(self, code: int, msg: str):
        body = json.dumps({"error": msg}, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self._cors()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_POST(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(min(length, 2_000_000))
            req_data = json.loads(raw.decode("utf-8") or "{}")
        except Exception:
            return self._json_err(400, "Noto'g'ri JSON")

        url = str(req_data.get("url") or "").strip()
        method = str(req_data.get("method") or "GET").upper()
        if method not in ("GET", "POST"):
            return self._json_err(405, "Faqat GET/POST ruxsat etilgan")
        if not is_safe_url(url):
            return self._json_err(400, "Faqat tashqi HTTPS manzillarga ruxsat etiladi")

        headers = {}
        raw_h = req_data.get("headers") or {}
        if isinstance(raw_h, dict):
            for k, v in raw_h.items():
                kl = str(k).lower()
                if kl in ("host", "content-length", "connection", "origin", "referer"):
                    continue
                headers[str(k)] = str(v)
        headers.setdefault("User-Agent", "BaxtiAI-Proxy/1.0")

        body_bytes = None
        if method == "POST" and "body" in req_data and req_data["body"] is not None:
            b = req_data["body"]
            body_bytes = b.encode("utf-8") if isinstance(b, str) else json.dumps(b).encode("utf-8")
            headers.setdefault("Content-Type", "application/json")

        req = urllib.request.Request(url, data=body_bytes, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=55) as resp:
                ct = resp.headers.get("Content-Type") or "application/json; charset=utf-8"
                self.send_response(resp.status)
                self._cors()
                self.send_header("Content-Type", ct)
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                while True:
                    chunk = resp.read(4096)
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    self.wfile.flush()
        except urllib.error.HTTPError as e:
            err_body = e.read()[:16384]
            ct = e.headers.get("Content-Type") or "text/plain; charset=utf-8"
            self.send_response(e.code)
            self._cors()
            self.send_header("Content-Type", ct)
            self.send_header("Content-Length", str(len(err_body)))
            self.end_headers()
            self.wfile.write(err_body)
        except Exception as e:
            self._json_err(502, f"Proxy xatosi: {e}")
